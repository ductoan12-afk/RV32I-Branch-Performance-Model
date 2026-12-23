import csv
import sys
from pathlib import Path
from dataclasses import replace

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "models"))

from trace_reader import read_trace
from architecture_config import get_architecture
from model_m0 import measurement_window
import model_m2

# =====================================================
# Architecture configurations
# =====================================================

ARCH = {

    "SODOR_A": replace(
        get_architecture("A"),
        name="SODOR_A",
        branch_penalty=2,
        jump_penalty=2
    ),

    "SODOR_C2": replace(
        get_architecture("C2"),
        name="SODOR_C2",
        branch_penalty=1,
        jump_penalty=2
    )

}

model_m2.get_architecture = lambda name: (
    ARCH[name] if name in ARCH
    else get_architecture(name)
)

# =====================================================
# Baseline measurements
# =====================================================

baseline_file = Path(
    "benchmark_results/sodor_a_validation.csv"
)

with baseline_file.open() as f:
    baseline = list(csv.DictReader(f))

assert len(baseline) == 17

assert len({
    row["benchmark"] for row in baseline
}) == 17

assert all(
    row["status"] == "PASS"
    for row in baseline
)

# =====================================================
# Prediction
# =====================================================

output = Path(
    "benchmark_results_c2/sodor_c2_predictions.csv"
)

fields = [
    "benchmark",
    "retired",
    "branches",
    "taken",
    "jumps",
    "baseline_cycles",
    "pred_stall_a",
    "pred_stop_stall_a",
    "total_stall",
    "branch_stall",
    "stop_stall",
    "delta_stalls",
    "m0_cycles",
    "cycles",
    "cpi"
]

print(
    f"{'Benchmark':18s} "
    f"{'SODOR_A':>10s} "
    f"{'M0':>10s} "
    f"{'M2':>10s} "
    f"{'DeltaS':>8s} "
    f"{'Stall C':>9s} "
    f"{'BranchS':>9s}"
)

print("-" * 90)

with output.open("w", newline="") as f:

    writer = csv.DictWriter(
        f, fieldnames=fields
    )

    writer.writeheader()

    for row in baseline:

        name = row["benchmark"]

        ca = int(row["rtl_cycles"])

        trace = read_trace(
            ROOT / "traces/spike/embench_1m" /
            f"{name}.csv"
        )

        w = measurement_window(trace)
        roi = trace[w.start:w.stop]

        n = len(roi)

        b = sum(
            x.instruction.is_branch
            for x in roi
        )

        t = sum(
            x.taken is True
            for x in roi
        )

        j = sum(
            x.instruction.is_jump
            for x in roi
        )

        # Predict stalls independently.
        # No measured stall counters are used.

        sa = model_m2.estimate_stalls_m2(
            trace, "SODOR_A"
        )

        sc = model_m2.estimate_stalls_m2(
            trace, "SODOR_C2"
        )

        delta_s = sc.cycle_cost - sa.cycle_cost

        delta_p = (
            ARCH["SODOR_A"].branch_penalty
            - ARCH["SODOR_C2"].branch_penalty
        )

        # M0: control-hazard reduction only.

        m0_cycles = ca - delta_p*t

        # M2: control + dynamic data hazards.

        m2_cycles = m0_cycles + delta_s

        assert m2_cycles >= n

        writer.writerow({

            "benchmark": name,
            "retired": n,
            "branches": b,
            "taken": t,
            "jumps": j,

            "baseline_cycles": ca,

            "pred_stall_a": sa.total,
            "pred_stop_stall_a": sa.stop,

            "total_stall": sc.total,
            "branch_stall": sc.branch,
            "stop_stall": sc.stop,

            "delta_stalls": delta_s,

            "m0_cycles": m0_cycles,
            "cycles": m2_cycles,

            "cpi": f"{m2_cycles/n:.9f}"

        })

        f.flush()

        print(
            f"{name:18s} "
            f"{ca:10d} "
            f"{m0_cycles:10d} "
            f"{m2_cycles:10d} "
            f"{delta_s:8d} "
            f"{sc.total:9d} "
            f"{sc.branch:9d}",
            flush=True
        )

        del roi
        del trace

print("=" * 90)
print("ALL 17 SODOR_C2 PREDICTIONS COMPLETED")
print(output)
