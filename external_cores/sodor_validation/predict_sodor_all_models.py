import csv
import sys
import gc
from pathlib import Path
from dataclasses import replace

# ============================================================
# PATHS AND IMPORTS
# ============================================================

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[1]

sys.path.insert(0, str(ROOT / "models"))

from trace_reader import read_trace
from architecture_config import get_architecture
from model_m0 import measurement_window

import model_m1

# ============================================================
# ARCHITECTURE CONFIGURATIONS
# ============================================================

ARCH = {
    "SODOR_A": replace(
        get_architecture("A"),
        name="SODOR_A",
        branch_penalty=2,
        jump_penalty=2
    ),

    "SODOR_C": replace(
        get_architecture("C"),
        name="SODOR_C",
        branch_penalty=1,
        jump_penalty=2
    ),

    "SODOR_C2": replace(
        get_architecture("C2"),
        name="SODOR_C2",
        branch_penalty=1,
        jump_penalty=2
    )
}

model_m1.get_architecture = lambda name: (
    ARCH[name] if name in ARCH
    else get_architecture(name)
)

CPUS = ["SODOR_A", "SODOR_C", "SODOR_C2"]

TARGETS = ["SODOR_C", "SODOR_C2"]

# ============================================================
# EXISTING PREDICTION AND RTL VALIDATION FILES
# ============================================================

FOLDERS = {
    "SODOR_A": BASE / "benchmark_results",
    "SODOR_C": BASE / "benchmark_results_c",
    "SODOR_C2": BASE / "benchmark_results_c2"
}


def load_csv(path):

    with path.open(newline="") as f:
        rows = list(csv.DictReader(f))

    assert len(rows) == 17, path

    data = {
        row["benchmark"]: row
        for row in rows
    }

    assert len(data) == 17, path

    return data


RTL = {}
OLD = {}

for cpu in CPUS:

    folder = FOLDERS[cpu]
    prefix = cpu.lower()

    RTL[cpu] = load_csv(
        folder / f"{prefix}_validation.csv"
    )

    OLD[cpu] = load_csv(
        folder / f"{prefix}_predictions.csv"
    )

    assert all(
        r["status"] == "PASS"
        for r in RTL[cpu].values()
    )

BENCHMARKS = list(RTL["SODOR_A"])

for cpu in CPUS:

    assert set(RTL[cpu]) == set(BENCHMARKS)
    assert set(OLD[cpu]) == set(BENCHMARKS)

# ============================================================
# RTL COUNTER COLUMN IDENTIFICATION
# ============================================================

def get_field(row, candidates):

    for key in candidates:
        if key in row:
            return int(row[key])

    raise KeyError(
        f"Expected one of {candidates}; "
        f"available fields: {list(row)}"
    )


def measured_values(row):

    cycles = get_field(
        row,
        ["rtl_cycles"]
    )

    stalls = get_field(
        row,
        [
            "rtl_stall",
            "rtl_stalls",
            "rtl_total_stall",
            "rtl_total_stalls",
            "rtl_stall_count",
            "rtl_total_stall_count"
        ]
    )

    branch_stalls = get_field(
        row,
        [
            "rtl_branch_stall",
            "rtl_branch_stalls",
            "rtl_branch_stall_count"
        ]
    )

    return cycles, stalls, branch_stalls


# Check all measured counters before reading large traces.

MEASURED = {}

for cpu in CPUS:

    MEASURED[cpu] = {
        name: measured_values(RTL[cpu][name])
        for name in BENCHMARKS
    }

# ============================================================
# OUTPUT FILES
# ============================================================

OUT = BASE / "benchmark_results_all_models"
OUT.mkdir(exist_ok=True)

DETAIL = OUT / "predictions_summary.csv"
SUMMARY = OUT / "accuracy_summary.csv"

fields = [
    "benchmark",
    "cpu",
    "retired",
    "taken",

    "rtl_cycles",
    "rtl_stall",
    "rtl_branch_stall",

    "M0_cycles",
    "M1_cycles",
    "M2_cycles",

    "M1_stall",
    "M2_stall",

    "M1_branch_stall",
    "M2_branch_stall",

    "M1_stop_stall",
    "M2_stop_stall",

    "M0_cycle_error",
    "M1_cycle_error",
    "M2_cycle_error",

    "M1_stall_error",
    "M2_stall_error",

    "M1_branch_stall_error",
    "M2_branch_stall_error"
]

results = []

# ============================================================
# RUN M1 AND COLLECT M0/M2
# ============================================================

with DETAIL.open("w", newline="") as f:

    writer = csv.DictWriter(
        f,
        fieldnames=fields
    )

    writer.writeheader()

    for index, name in enumerate(BENCHMARKS, 1):

        print(
            f"\n[{index}/17] {name}",
            flush=True
        )

        trace = read_trace(
            ROOT / "traces/spike/embench_1m"
            / f"{name}.csv"
        )

        w = measurement_window(trace)

        n = w.stop - w.start

        t = sum(
            trace[i].taken is True
            for i in range(w.start, w.stop)
        )

        ca = MEASURED["SODOR_A"][name][0]

        # Independently estimate M1 stalls for all CPUs.

        m1 = {}

        for cpu in CPUS:

            m1[cpu] = model_m1.estimate_stalls_m1(
                trace,
                cpu
            )

        sa1 = m1["SODOR_A"]

        old_a = OLD["SODOR_A"][name]

        sa2_cost = (
            int(old_a["total_stall"])
            + int(old_a["stop_stall"])
        )

        for cpu in CPUS:

            old = OLD[cpu][name]

            assert int(old["retired"]) == n
            assert int(old["taken"]) == t

            rtl_c, rtl_s, rtl_bs = (
                MEASURED[cpu][name]
            )

            s1 = m1[cpu].total
            bs1 = m1[cpu].branch
            stop1 = m1[cpu].stop

            s2 = int(old["total_stall"])
            bs2 = int(old["branch_stall"])
            stop2 = int(old["stop_stall"])

            # Verify existing M2 results against RTL.

            assert s2 == rtl_s, (name, cpu, "stall")
            assert bs2 == rtl_bs, (name, cpu, "branch stall")

            assert int(old["cycles"]) == rtl_c, (
                name, cpu, "cycles"
            )

            if cpu == "SODOR_A":

                # Baseline cycle count is an input,
                # not a target prediction.

                c0 = c1 = c2 = ""

                e0 = e1 = e2 = ""

            else:

                delta_p = (
                    ARCH["SODOR_A"].branch_penalty
                    - ARCH[cpu].branch_penalty
                )

                # M0: control hazard only.

                c0 = ca - delta_p * t

                # M1: static data-hazard estimation.

                c1 = c0 + (
                    m1[cpu].cycle_cost
                    - sa1.cycle_cost
                )

                # M2: saved dynamic data-hazard results.

                c2 = int(old["cycles"])

                # Verify differential equations.

                assert c0 == int(old["m0_cycles"])

                assert c2 == c0 + (
                    s2 + stop2 - sa2_cost
                )

                assert c1 >= n

                e0 = c0 - rtl_c
                e1 = c1 - rtl_c
                e2 = c2 - rtl_c

            row = {
                "benchmark": name,
                "cpu": cpu,
                "retired": n,
                "taken": t,

                "rtl_cycles": rtl_c,
                "rtl_stall": rtl_s,
                "rtl_branch_stall": rtl_bs,

                "M0_cycles": c0,
                "M1_cycles": c1,
                "M2_cycles": c2,

                "M1_stall": s1,
                "M2_stall": s2,

                "M1_branch_stall": bs1,
                "M2_branch_stall": bs2,

                "M1_stop_stall": stop1,
                "M2_stop_stall": stop2,

                "M0_cycle_error": e0,
                "M1_cycle_error": e1,
                "M2_cycle_error": e2,

                "M1_stall_error": s1 - rtl_s,
                "M2_stall_error": s2 - rtl_s,

                "M1_branch_stall_error": bs1 - rtl_bs,
                "M2_branch_stall_error": bs2 - rtl_bs
            }

            writer.writerow(row)
            results.append(row)

            f.flush()

            print(
                f"{cpu:10s} "
                f"M1 cycle error={str(e1):>8s} "
                f"stall error={s1-rtl_s:8d} "
                f"branch stall error={bs1-rtl_bs:8d}",
                flush=True
            )

        del trace
        gc.collect()

assert len(results) == 51

# ============================================================
# ACCURACY METRICS
# ============================================================

def calculate_metrics(rows, predicted, measured):

    errors = [
        r[predicted] - r[measured]
        for r in rows
    ]

    count = len(errors)

    exact = sum(
        e == 0 for e in errors
    )

    mae = sum(
        abs(e) for e in errors
    ) / count

    epr = 100 * exact / count

    max_error = max(
        abs(e) for e in errors
    )

    if measured == "rtl_cycles":

        percentages = [
            abs(r[predicted] - r[measured])
            / r[measured] * 100
            for r in rows
        ]

        mape = sum(percentages) / count

        max_ape = max(percentages)

    else:

        # MAPE is not used for stall counts.

        mape = ""
        max_ape = ""

    return {
        "cases": count,
        "exact": exact,
        "EPR_percent": f"{epr:.6f}",
        "MAE_cycles": f"{mae:.6f}",
        "MAPE_percent": (
            f"{mape:.6f}" if mape != "" else ""
        ),
        "max_absolute_error": max_error,
        "max_APE_percent": (
            f"{max_ape:.6f}" if max_ape != "" else ""
        )
    }


summary = []

metrics = [
    ("cycles", "rtl_cycles", ["M0", "M1", "M2"]),
    ("stall", "rtl_stall", ["M1", "M2"]),
    ("branch_stall", "rtl_branch_stall", ["M1", "M2"])
]

for scope in ["ALL"] + CPUS:

    for metric, measured, models in metrics:

        rows = [
            r for r in results
            if scope == "ALL" or r["cpu"] == scope
        ]

        if metric == "cycles":

            rows = [
                r for r in rows
                if r["cpu"] in TARGETS
            ]

        if not rows:
            continue

        for model in models:

            accuracy = calculate_metrics(
                rows,
                f"{model}_{metric}",
                measured
            )

            summary.append({
                "scope": scope,
                "metric": metric,
                "model": model,
                **accuracy
            })

with SUMMARY.open("w", newline="") as f:

    writer = csv.DictWriter(
        f,
        fieldnames=list(summary[0])
    )

    writer.writeheader()
    writer.writerows(summary)

# ============================================================
# PRINT SUMMARY
# ============================================================

print("\n" + "=" * 90)
print("OVERALL PREDICTION ACCURACY")
print("=" * 90)

print(
    f"{'Metric':16s} "
    f"{'Model':6s} "
    f"{'Exact':9s} "
    f"{'EPR (%)':>12s} "
    f"{'MAE':>14s} "
    f"{'MAPE (%)':>12s}"
)

for r in summary:

    if r["scope"] != "ALL":
        continue

    exact = f'{r["exact"]}/{r["cases"]}'

    print(
        f'{r["metric"]:16s} '
        f'{r["model"]:6s} '
        f'{exact:9s} '
        f'{r["EPR_percent"]:>12s} '
        f'{r["MAE_cycles"]:>14s} '
        f'{r["MAPE_percent"]:>12s}'
    )

print("=" * 90)

print("ALL 51 CASES COMPLETED")
print("Existing M2 results verified against RTL.")
print(DETAIL)
print(SUMMARY)
