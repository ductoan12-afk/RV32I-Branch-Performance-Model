"""Validate archived Vivado reports and regenerate matched-directive statistics.

Python 3.10+, standard library only. Run from any working directory.
"""
import csv
import io
import math
import re
import statistics as stats
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CPUS = ("A", "C", "C1", "C2", "C3")
DIRECTIVES = ("Default", "Explore", "ExtraNetDelay_high", "ExtraNetDelay_low",
              "AltSpreadLogic_high", "AltSpreadLogic_low", "AltSpreadLogic_medium", "ExtraTimingOpt")
PERIOD = dict(zip(CPUS, (7.299, 8.333, 7.246, 8.000, 6.711)))
REPORTS = ("clocks", "critical_paths", "route_status", "timing_summary",
           "utilization", "utilization_hierarchical")
CLK = "clk_out1_clk_wiz_0"


def need(condition, message):
    if not condition:
        raise ValueError(message)


def read_csv(path):
    with path.open(newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def match(pattern, s):
    m = re.search(pattern, s, re.M)
    need(m is not None, f"Missing report field: {pattern}")
    return m


def equal(a, b):
    return abs(float(a) - float(b)) <= 0.000501


def scan():
    result = []
    with ZipFile(HERE / "FPGA_multiseed.zip") as z:
        need(z.testzip() is None, "Invalid ZIP CRC")
        expected = set()
        def get(name):
            expected.add(name)
            return z.read(name).decode("utf-8-sig")
        for cpu in CPUS:
            base = f"FPGA_multiseed/CPU_{cpu}/reports/"
            rows = list(csv.DictReader(io.StringIO(get(base + f"multiseed_{cpu}.csv"))))
            need(len(rows) == 8 and {r["directive"] for r in rows} == set(DIRECTIVES), cpu)
            for r in rows:
                d = r["directive"]
                label = f"{cpu}/{d}"
                need(r["cpu"] == cpu, label)
                reports = {n: get(base + d + "/" + n + ".rpt") for n in REPORTS}
                ts = reports["timing_summary"]
                need("Vivado v.2019.2" in ts and "7vx485t-ffg1761" in ts
                     and "-2  PRODUCTION" in ts, label)
                period = float(match(r"^\s*" + CLK + r"\s+\{[^}]+\}\s+(\d+\.\d+)", ts)[1])
                clock_period = float(match(r"^\s*" + CLK + r"\s+(\d+\.\d+)\s+\{", reports["clocks"])[1])
                need(equal(period, PERIOD[cpu]) and equal(period, clock_period)
                     and equal(period, r["period_ns"]), label)
                g = match(r"^\s*(-?\d+\.\d+\s+-?\d+\.\d+\s+\d+\s+\d+\s+-?\d+\.\d+\s+-?\d+\.\d+\s+\d+\s+\d+\s+-?\d+\.\d+\s+-?\d+\.\d+\s+\d+\s+\d+)\s*$", ts)[1].split()
                c = match(r"^\s*" + CLK + r"\s+(-?\d+\.\d+\s+-?\d+\.\d+\s+\d+\s+\d+\s+-?\d+\.\d+\s+-?\d+\.\d+\s+\d+\s+\d+)", ts)[1].split()
                wns, whs = float(c[0]), float(c[4])
                for actual, key in ((wns, "wns_ns"), (whs, "whs_ns"), (g[0], "global_wns_ns"), (g[4], "global_whs_ns")):
                    need(equal(actual, r[key]), label + " " + key)
                fmax = 1000 / (period - wns)
                need(equal(fmax, r["fmax_mhz"]), label + " Fmax")
                cp = reports["critical_paths"]
                need(equal(match(r"^Slack \([^)]*\)\s*:\s*(-?\d+\.\d+)ns", cp)[1], wns), label)
                src = match(r"^\s*Source:\s+(\S+)", cp)[1]
                dst = match(r"^\s*Destination:\s+(\S+)", cp)[1]
                need(src.startswith("u_cpu_demo/") and dst.startswith("u_cpu_demo/"), label)
                route = reports["route_status"]
                count = lambda name: int(match(r"# of " + name + r"\.+\s*:\s*(\d+)", route)[1])
                need(count("routable nets") == count("fully routed nets") and count("nets with routing errors") == 0, label)
                hierarchy = reports["utilization_hierarchical"]
                def util_row(name):
                    return [v.strip() for v in match(r"^\|\s*" + name + r"\s*\|([^\n]+)", hierarchy)[1].strip("|").split("|")]
                top, subsystem = util_row("rv32i_top_mmio_demo_vc707"), util_row("u_cpu_demo")
                need(int(top[1]) == int(r["lut"]) and int(top[5]) == int(r["ff"]), label + " utilization")
                need("There are 0 register/latch pins with no clock." in ts
                     and "There are 0 pins that are not constrained for maximum delay." in ts, label)
                ni = int(match(r"There are (\d+) input ports with no input delay specified", ts)[1])
                no = int(match(r"There are (\d+) ports with no output delay specified", ts)[1])
                passed = all(float(g[i]) >= 0 for i in (0, 4, 8)) and all(int(g[i]) == 0 for i in (2, 6, 10))
                result.append(dict(cpu=cpu, directive=d, period_ns=period, cpu_wns_ns=wns, cpu_whs_ns=whs,
                    global_wns_ns=float(g[0]), global_tns_ns=float(g[1]), global_whs_ns=float(g[4]),
                    global_ths_ns=float(g[5]), global_wpws_ns=float(g[8]), timing_pass=int(passed),
                    estimated_fmax_mhz=round(fmax, 6), whole_design_lut=int(top[1]), whole_design_ff=int(top[5]),
                    subsystem_lut=int(subsystem[1]), subsystem_ff=int(subsystem[5]),
                    missing_input_delay_ports=ni, missing_output_delay_ports=no,
                    critical_path_source=src, critical_path_destination=dst))
        need({i.filename for i in z.infolist() if not i.is_dir()} == expected, "Unexpected ZIP contents")
        need(len(expected) == 245 and len(result) == 40, "Incorrect report count")
    return result


def main():
    rows = scan()
    cm = {r["cpu"]: int(r["fpga_cycles"]) for r in read_csv(ROOT / "experiments/coremark/results/coremark_iter10_results.csv") if r["register_file"] == "RF1"}
    em = {"A": {r["benchmark"]: int(r["cycles"]) for r in read_csv(ROOT / "experiments/embench_1m/results/cpu_a_measured.csv")}}
    for cpu in CPUS[1:]:
        em[cpu] = {r["benchmark"]: int(r["cycles"]) for r in read_csv(ROOT / "evidence/paper/Embench_FPGA_validation.csv") if r["cpu"] == cpu and r["register_file"] == "RF1"}
        need(len(em[cpu]) == 17 and em[cpu].keys() == em["A"].keys(), cpu)
    need(set(cm) == set(CPUS), "Missing RF1 CoreMark cycles")
    fs = {(r["cpu"], r["directive"]): r["estimated_fmax_mhz"] for r in rows}
    for r in rows:
        cpu, d, f = r["cpu"], r["directive"], r["estimated_fmax_mhz"]
        ratio = f / fs["A", d]
        speedups = [ratio * em["A"][b] / em[cpu][b] for b in em["A"]]
        r.update(coremark_cycles=cm[cpu], estimated_coremark_ms=round(cm[cpu]/f/1000, 6),
                 coremark_speedup_vs_A=round(ratio*cm["A"]/cm[cpu], 6),
                 embench_geomean_speedup_vs_A=round(stats.geometric_mean(speedups), 6),
                 embench_workloads_faster_than_A=sum(s > 1 for s in speedups))
    summary = []
    for cpu in CPUS:
        rr = [r for r in rows if r["cpu"] == cpu]
        f = [r["estimated_fmax_mhz"] for r in rr]
        out = dict(cpu=cpu, runs=len(rr), timing_passes=sum(r["timing_pass"] for r in rr),
                   min_fmax_mhz=min(f), median_fmax_mhz=round(stats.median(f),6), max_fmax_mhz=max(f),
                   mean_fmax_mhz=round(stats.mean(f),6), sample_sd_mhz=round(stats.stdev(f),6),
                   range_pct_of_median=round(100*(max(f)-min(f))/stats.median(f),6))
        for key in ("estimated_coremark_ms", "coremark_speedup_vs_A", "embench_geomean_speedup_vs_A"):
            values = [r[key] for r in rr]
            out.update({f"{key}_{k}": v for k,v in (("min",min(values)),("median",round(stats.median(values),6)),("max",max(values)))})
        out.update(coremark_directives_faster_than_A=sum(r["coremark_speedup_vs_A"]>1 for r in rr),
                   embench_directives_gm_faster_than_A=sum(r["embench_geomean_speedup_vs_A"]>1 for r in rr),
                   embench_workload_directive_pairs_faster_than_A=sum(r["embench_workloads_faster_than_A"] for r in rr))
        summary.append(out)
    write_csv(HERE / "results.csv", rows)
    write_csv(HERE / "summary.csv", summary)
    print(f"PASS: 40 routed runs, 240 reports, 5 source CSVs; {sum(r['timing_pass'] for r in rows)} timing-clean at configured constraints.")
    for r in summary:
        print(r["cpu"], r["timing_passes"], r["median_fmax_mhz"], r["coremark_speedup_vs_A_median"], r["embench_geomean_speedup_vs_A_median"])


if __name__ == "__main__":
    main()
