#!/usr/bin/env python3
"""Recompute manuscript comparisons using archived inputs, not fresh hardware runs."""
import csv
import re
import sys
from pathlib import Path
from statistics import mean, geometric_mean

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "models"))
from model_m0 import predict_m0
from model_m1 import estimate_stalls_m1
from model_m2 import estimate_stalls_m2
from trace_reader import read_trace

CPUS = ("A", "C", "C1", "C2", "C3")
EMB = "experiments/embench_1m/results"
CORE = "experiments/coremark/results"
SODOR = "external_cores/sodor_validation"


def rows(path):
    with (ROOT / path).open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def check(actual, expected, label):
    if actual != expected:
        raise ValueError(f"{label}: got {actual!r}, expected {expected!r}")


def index(data, *fields):
    result = {tuple(r[f] for f in fields): r for r in data}
    check(len(result), len(data), f"unique keys {fields}")
    return result


def small_traces():
    datasets = [
        ("experiments/directed_dependency/results/directed_dependency_results (1).csv",
         {"D1":"D1_dual_dependency", "D2.1":"D2_1_independent", "D2.2":"D2_2_dependent",
          "D3.1":"D3_1_not_taken", "D3.2":"D3_2_taken"}, True),
        ("experiments/synthetic_branch/results/VI_C1_synthetic_branch_results.csv",
         {f"SB{i:02}":f"SB{i:02}" for i in range(1,11)}, False),
        ("experiments/synthetic_dependency/results/VI_C2_synthetic_dependency_results.csv",
         {f"SD{i:02}":f"SD{i:02}" for i in range(1,9)}, False),
    ]
    cases = 0
    for path, mapping, directed in datasets:
        data = index(rows(path), "workload", "cpu")
        check(len(data), 5*len(mapping), path)
        exact = [0, 0, 0]
        for workload, filename in mapping.items():
            trace = read_trace(ROOT / f"traces/spike/{filename}.csv")
            baseline = int(data[workload,"A"]["fpga_cycles"])
            sa1, sa2 = estimate_stalls_m1(trace, "A"), estimate_stalls_m2(trace, "A")
            for cpu in CPUS:
                row = data[workload,cpu]
                tag = f"{workload}/{cpu}"
                m0 = predict_m0(trace, baseline, cpu)
                s1, s2 = estimate_stalls_m1(trace,cpu), estimate_stalls_m2(trace,cpu)
                check(m0.retired,int(row["retired"]),tag+" retired")
                for field, actual in (("fpga_total_stalls" if directed else "fpga_total_stall",s2.total),
                                      ("fpga_branch_stalls" if directed else "fpga_branch_stall",s2.branch)):
                    if row[field] != "":
                        check(actual,int(row[field]),tag+" "+field)
                if cpu == "A":
                    continue
                vals = (m0.predicted_cycles,m0.predicted_cycles+s1.cycle_cost-sa1.cycle_cost,
                        m0.predicted_cycles+s2.cycle_cost-sa2.cycle_cost)
                for j,value in enumerate(vals):
                    col = f"M{j}_cycles" if directed else f"m{j}_cycles"
                    check(value,int(row[col]),tag+" "+col)
                    exact[j] += value == int(row["fpga_cycles"])
                cases += 1
        check(exact[2],4*len(mapping),path+" M2 exact")
        if directed:
            check(exact,[13,15,20],"directed exact")
        print(f"{len(mapping)} traces: M0/M1/M2 exact {exact}; {4*len(mapping)} targets")
    check(cases,92,"small-trace target cases")
    print("PASS: 23 traces, 276 recomputed target predictions.")


def sodor_logs():
    allrows = index(rows(f"{SODOR}/benchmark_results_all_models/predictions_summary.csv"),"benchmark","cpu")
    a = index(rows(f"{EMB}/cpu_a_measured.csv"),"benchmark")
    for suffix in ("a","c","c2"):
        directory = ROOT / SODOR / ("benchmark_results" if suffix=="a" else f"benchmark_results_{suffix}")
        data = rows(str((directory/f"sodor_{suffix}_validation.csv").relative_to(ROOT)))
        check(len(data),17,"Sodor "+suffix)
        for row in data:
            b = row["benchmark"]
            tag = f"Sodor {suffix}/{b}"
            log = (directory/f"{b}_result.log").read_text()
            trace = (directory/f"{b}_trace_check.log").read_text()
            check("SODOR_BENCHMARK: PASS" in log,True,tag)
            check("TRACE COMPARISON: PASS" in trace,True,tag)
            check(row["status"],"PASS",tag)
            for title,key in (("Cycles","cycles"),("Retired","retired"),("Branches","branches"),("Taken","taken"),
                              ("Total stall","total_stall"),("Branch stall","branch_stall"),("STOP stall","stop_stall")):
                m = re.search(r"^"+re.escape(title)+r"\s*=\s*(\d+)\s*$",log,re.M)
                check(int(m.group(1)),int(row["rtl_"+key]),tag+" "+key)
                check(int(row["delta_"+key]),0,tag+" delta "+key)
            for title,key in (("ROI retired","retired"),("ROI branches","branches"),("ROI taken","taken")):
                m = re.search(r"^"+title+r"\s*=\s*(\d+)\s*$",trace,re.M)
                check(int(m.group(1)),int(a[(b,)][key]),tag+" "+title)
                check(int(row["rtl_"+key]),int(a[(b,)][key]),tag+" "+key)
            for title in ("PC mismatches","Instruction mismatch","Outcome mismatches","Marker mismatches"):
                m = re.search(r"^"+title+r"\s*=\s*(\d+)\s*$",trace,re.M)
                check(int(m.group(1)),0,tag+" "+title)
            combined = allrows[b,"SODOR_"+suffix.upper()]
            for col,src in (("rtl_cycles","rtl_cycles"),("rtl_stall","rtl_total_stall"),("rtl_branch_stall","rtl_branch_stall")):
                check(int(combined[col]),int(row[src]),tag+" combined "+col)
    print("PASS: 51 archived Sodor RTL/Spike trace-check pairs and counters.")


def table_iii():
    fpga = index(rows("evidence/paper/Embench_FPGA_validation.csv"),"benchmark","cpu")
    measured = index(rows(f"{EMB}/cpu_a_measured.csv"),"benchmark")
    predictions = rows(f"{EMB}/predictions_summary.csv")
    fpga_data = []
    for r in predictions:
        source = measured[(r["benchmark"],)] if r["cpu"]=="A" else fpga[r["benchmark"],r["cpu"]]
        fpga_data.append(dict(r, actual=source["cycles"], stall=source["stall"], branch=source["branch_stall"],
                              target=r["cpu"]!="A"))
    sodor_data = [dict(r, actual=r["rtl_cycles"],stall=r["rtl_stall"],branch=r["rtl_branch_stall"],target=r["cpu"]!="SODOR_A")
                  for r in rows(f"{SODOR}/benchmark_results_all_models/predictions_summary.csv")]
    coremark_data = []
    for r in rows(f"{CORE}/coremark_iter10_results.csv"):
        coremark_data.append(dict(actual=r["fpga_cycles"],stall=r["fpga_total_stall"],branch=r["fpga_branch_stall"],
                                  target=r["cpu"]!="A", **{f"M{j}_cycles":r[f"m{j}_cycles"] for j in range(3)},
                                  **{f"M{j}_{key}":r[f"m{j}_{src}"] for j in (1,2) for key,src in (("stall","total_stall"),("branch_stall","branch_stall"))}))
    expected = {
        "FPGA": [(17,97141.29,4.984,24.519,None,None),(49,5570.99,.199,1.963,43,66),(68,0,0,0,85,85)],
        "Sodor": [(17,56447.38,3.355,17.328,None,None),(24,5399.74,.225,2.265,26,41),(34,0,0,0,51,51)],
        "CoreMark": [(1,1054519.50,8.214,18.315,None,None),(2,12946,.101,.215,3,3),(4,0,0,0,5,5)],
    }
    for name,data in (("FPGA",fpga_data),("Sodor",sodor_data),("CoreMark",coremark_data)):
        for j in range(3):
            target = [r for r in data if r["target"]]
            errors = [abs(int(r[f"M{j}_cycles"])-int(r["actual"])) for r in target]
            ape = [100*e/int(r["actual"]) for e,r in zip(errors,target)]
            actual = (errors.count(0),round(mean(errors),2),round(mean(ape),3),round(max(ape),3),
                      sum(int(r[f"M{j}_stall"])==int(r["stall"]) for r in data) if j else None,
                      sum(int(r[f"M{j}_branch_stall"])==int(r["branch"]) for r in data) if j else None)
            check(actual,expected[name][j],f"Table III {name} M{j}")
            print(f"Table III {name} M{j}: exact {actual[0]}/{len(target)}, MAE {actual[1]}, MAPE {actual[2]}%, max {actual[3]}%")
    print("PASS: all nine Table III rows.")


def derived_results():
    f = {r["cpu"]:int(r["mhz"]) for r in rows("evidence/paper/rf1.csv")}
    cm = index(rows(f"{CORE}/coremark_iter10_results.csv"),"cpu")
    check([int(cm[c,]["fpga_cycles"]) for c in CPUS],[12340213,11062983,11805949,12057573,13543505],"Table II cycles")
    check([round(int(cm[c,]["fpga_cycles"])/int(cm[c,]["retired"]),3) for c in CPUS],[1.640,1.470,1.569,1.602,1.800],"Table II CPI")
    check([round(int(cm[c,]["fpga_cycles"])/f[c]/1000,3) for c in CPUS],[90.075,92.192,85.550,96.461,90.896],"Table II ms")
    base = int(cm["A",]["fpga_cycles"])
    check([round(f["A"]*int(cm[c,]["fpga_cycles"])/base,1) for c in CPUS[1:]],[122.8,131.1,133.9,150.4],"CoreMark break-even")
    am = index(rows(f"{EMB}/cpu_a_measured.csv"),"benchmark")
    fpga = index(rows("evidence/paper/Embench_FPGA_validation.csv"),"benchmark","cpu")
    # Equal workload weighting: geometric mean of individual cycle ratios.
    ratios = [geometric_mean(int(fpga[b,c]["cycles"])/int(am[b,]["cycles"]) for b, in am) for c in CPUS[1:]]
    check([round(f["A"]*x,1) for x in ratios],[126.8,131.0,134.9,142.6],"Embench break-even")
    check([round(f[c]/(f["A"]*x),4) for c,x in zip(CPUS[1:],ratios)],[.9464,1.0536,.9264,1.0446],"Embench speedup")
    check([sum(int(am[b,]["cycles"])/f["A"]>int(fpga[b,c]["cycles"])/f[c] for b, in am) for c in CPUS[1:]],[2,17,0,12],"Embench faster counts")
    log = (ROOT/"experiments/control_data_coupling/pattern_validation.log").read_text()
    pattern = re.findall(r"^(\S+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+PASS\s*$",log,re.M)
    check(len(pattern),17,"coupling workloads")
    for b,t,k,d,ch,stop,mm in pattern:
        check(int(t),int(am[b,]["taken"]),b+" taken")
        check((k,k,"0","0"),(d,ch,stop,mm),b+" coupling")
    t=sum(int(r[1]) for r in pattern); k=sum(int(r[2]) for r in pattern)
    check((t,k,round(100*k/t,2)),(2400473,148143,6.17),"coupling sum")
    run=rows("runtime/m2_vs_verilator.csv")
    n=sum(int(r["trace_instr"]) for r in run)
    m=sum(float(r["m2_s_all_configs"]) for r in run)
    v=sum(float(r["verilator_s_sodor_c2"]) for r in run)
    check((round(m*1e6/(10*n),2),round(v*1e6/n,2)),(5.94,3.99),"runtime normalization (10 configurations, author-confirmed)")
    print("PASS: CoreMark timing, break-even, speedup, coupling and runtime arithmetic.")


def main():
    small_traces()
    sodor_logs()
    table_iii()
    derived_results()


if __name__=="__main__":
    main()
