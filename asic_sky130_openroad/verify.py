#!/usr/bin/env python3
"""Verify the supplied SKY130 records without rerunning or changing them."""
import csv
import math
import re
from itertools import product
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent
CPUS = ("A", "C", "C1", "C2", "C3")
MODELS = {"OR": (4.41, 0.103), "R15": (1.5, 0.3), "R30": (3.0, 0.3)}
PERIODS = (8, 9, 10)


def read_csv(path):
    with path.open(newline="", encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))


def read(path):
    return path.read_text(encoding="utf-8")


def require(condition, context):
    if not condition:
        raise ValueError(str(context))


def field(pattern, text):
    match = re.search(pattern, text, re.M)
    require(match is not None, f"Missing field: {pattern}")
    return float(match.group(1))


def close(actual, expected, context, tol=0.000051):
    if not math.isclose(float(actual), float(expected), rel_tol=0, abs_tol=tol):
        raise ValueError(f"{context}: {actual} != {expected}")


def power_w(log):
    return field(r"^Total\s+\S+\s+\S+\s+\S+\s+(\S+)", log)


def main():
    cycles = {
        r["cpu"]: int(r["fpga_cycles"]) for r in read_csv(
            ROOT.parent / "experiments/coremark/results/coremark_iter10_results.csv")
        if r["register_file"] == "RF1" and r["iterations"] == "10"
    }
    require(set(cycles) == set(CPUS), "Missing RF1 CoreMark cycle counts")
    rows = read_csv(ROOT / "results/openroad_sram_runs_v2.csv")
    expected = set(product(MODELS, PERIODS, CPUS))
    keys = {(r["mem"], int(r["P"]), r["cpu"]) for r in rows}
    require(len(rows) == len(keys) == 45 and keys == expected, "Expected 45 unique runs")

    freq, areas, speed = {}, {}, {}
    for r in rows:
        key = (r["mem"], int(r["P"]), r["cpu"])
        mem, period, cpu = key
        directory = ROOT / "runs" / f"{mem}_P{period}" / cpu
        for filename in ("cpu_core.v", "synth.ys", "synth_stat.txt", "netlist.v",
                         "pnr.tcl", "pnr.log", "summary.txt"):
            require((directory / filename).stat().st_size > 0, directory / filename)
        tcl, log, summary = (read(directory / name) for name in
                             ("pnr.tcl", "pnr.log", "summary.txt"))
        require("RESULT_BEGIN" in log and "RESULT_END" in log and
                "[ERROR" not in log, f"{key}: incomplete/error log")
        require(re.search(r"^global_route\s*$", tcl, re.M), f"{key}: no global routing")
        close(field(r"^create_clock .*?-period ([\d.]+)", tcl), period, key)
        close(field(r"^set_input_delay ([\d.]+)", tcl),
              period / 2 + 0.41 if mem == "OR" else MODELS[mem][0], key)
        close(field(r"^set_output_delay ([\d.]+)", tcl), MODELS[mem][1], key)
        slack = field(r"^worst slack\s+([-\d.]+)", log)
        f = 1000 / (period - slack)
        freq[key] = f
        close(field(r"\bworst_slack=([-\d.]+)", summary), slack, key)
        close(field(r"\bfmax=([\d.]+)", summary), f, key)
        close(r["fmax"], f, key)
        close(r["fmax_r2r"], field(r"\bfmax_r2r=([\d.]+)", summary), key)
        close(r["area"], field(r"\barea=([\d.]+)", summary), key)
        close(r["area"], field(r"^Design area ([\d.]+)", log), key)
        close(r["p_mW"], field(r"\bp_total=([\deE.+-]+)", summary) * 1000, key)
        close(r["p_mW"], power_w(log) * 1000, key)
        areas[key] = field(r"Chip area for module.*?:\s+([\d.]+)", read(directory / "synth_stat.txt"))
    for r in rows:
        key = (r["mem"], int(r["P"]), r["cpu"])
        mem, period, cpu = key
        value = freq[key] / freq[(mem, period, "A")] * cycles["A"] / cycles[cpu]
        speed[key] = value
        close(r["speedup"], value, key)

    table_rows = read_csv(ROOT / "results/openroad_sram_table_v3.csv")
    table = {r["cpu"]: r for r in table_rows}
    require(len(table_rows) == len(table) == 5 and set(table) == set(CPUS),
            "Expected five summary rows")
    baseline_f = median(v for k, v in freq.items() if k[2] == "A")
    watts_a = power_w(read(ROOT / "power/A/power.log"))
    energy_a = watts_a * cycles["A"] / 100_000
    for cpu in CPUS:
        row = table[cpu]
        f = [v for k, v in freq.items() if k[2] == cpu]
        s = [v for k, v in speed.items() if k[2] == cpu]
        area = {v for k, v in areas.items() if k[2] == cpu}
        require(len(area) == 1 and len(s) == len(f) == 9, cpu)
        for prefix, values in (("f", f), ("sp", s)):
            for suffix, stat in (("min", min), ("med", median), ("max", max)):
                close(row[f"{prefix}_{suffix}"], stat(values), cpu)
        close(row["wins"], sum(v > 1 for v in s), cpu)
        close(row["f_rel"], median(f) / baseline_f, cpu)
        close(row["fbe_rel"], cycles[cpu] / cycles["A"], cpu)

        directory = ROOT / "power" / cpu
        for name in ("final.v", "pnr.tcl", "act.tcl", "summary.txt", "power.log", "power_x.log"):
            require((directory / name).stat().st_size > 0, directory / name)
        log, low = (read(directory / name) for name in ("power.log", "power_x.log"))
        for value in (log, low):
            require("RESULT_BEGIN" in value and "RESULT_END" in value and
                    "[ERROR" not in value, f"{cpu}: incomplete/error power log")
        nominal, reduced = power_w(log), power_w(low)
        close(row["P_mW"], nominal * 1000, cpu)
        close(row["P_data_1pct_mW"], reduced * 1000, cpu)
        close(row["data_share_pct"], (nominal - reduced) / (0.99 * nominal) * 100, cpu)
        energy = nominal * cycles[cpu] / 100_000  # J -> mJ at 100 MHz
        close(row["E_mJ"], energy, cpu)
        close(row["dE_pct"], (energy / energy_a - 1) * 100, cpu)
        print(f"{cpu}: 9 runs; median {median(f):.4f} MHz, "
              f"speedup {median(s):.6f}, synthesis area {next(iter(area)):.4f} um^2, "
              f"power {nominal * 1000:.1f} mW, energy {energy:.4f} mJ")
    require(round(baseline_f, 1) == 124.7, "Unexpected baseline data set")
    require(all(v < 1 for k, v in speed.items() if k[2] != "A"),
            "Unexpected matched speedup")
    print("PASS: 45 SKY130 run records, five summary rows and five power record sets.")
    print("Archive arithmetic and log checks only; no hardware or OpenROAD rerun.")


if __name__ == "__main__":
    main()
