#!/usr/bin/env python3
"""Replay full archived FPGA benchmark traces against saved model predictions."""
import argparse
from verify_paper_results import ROOT, EMB, CORE, CPUS, rows, index, check
from model_m0 import predict_m0
from model_m1 import estimate_stalls_m1
from model_m2 import estimate_stalls_m2
from trace_reader import read_trace


def replay(name, path, data, coremark=False):
    trace = read_trace(path)
    base_col = "fpga_cycles" if coremark else "M2_cycles"
    baseline = int(data["A"][base_col])
    sa1 = estimate_stalls_m1(trace,"A")
    sa2 = estimate_stalls_m2(trace,"A")
    for cpu in CPUS:
        r = data[cpu]
        m0 = predict_m0(trace,baseline,cpu)
        s1 = sa1 if cpu=="A" else estimate_stalls_m1(trace,cpu)
        s2 = sa2 if cpu=="A" else estimate_stalls_m2(trace,cpu)
        values = (m0.predicted_cycles,m0.predicted_cycles+s1.cycle_cost-sa1.cycle_cost,
                  m0.predicted_cycles+s2.cycle_cost-sa2.cycle_cost)
        for j,v in enumerate(values):
            key = f"m{j}_cycles" if coremark else f"M{j}_cycles"
            if r[key]:
                check(v,int(r[key]),f"{name}/{cpu}/{key}")
        for j,s in ((1,s1),(2,s2)):
            fields = (f"m{j}_total_stall",f"m{j}_branch_stall",f"m{j}_stop_stall") if coremark else (f"M{j}_stall",f"M{j}_branch_stall")
            for key,actual in zip(fields,(s.total,s.branch,s.stop)):
                check(actual,int(r[key]),f"{name}/{cpu}/{key}")
        print(f"PASS {name}/{cpu}: M0/M1/M2={values}, M2 stalls={s2.total}/{s2.branch}",flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    bases=rows(f"{EMB}/cpu_a_measured.csv")
    p.add_argument("--benchmark", choices=[r["benchmark"] for r in bases])
    p.add_argument("--coremark",action="store_true",help="Replay only CoreMark instead of Embench")
    args=p.parse_args()
    if args.coremark and args.benchmark:
        p.error("choose --coremark or --benchmark")
    if args.coremark:
        data=rows(f"{CORE}/coremark_iter10_results.csv")
        replay("CoreMark",ROOT/"traces/spike/coremark_iter10.csv.gz",{r["cpu"]:r for r in data},True)
    else:
        pred=index(rows(f"{EMB}/predictions_summary.csv"),"benchmark","cpu")
        for r in bases:
            b=r["benchmark"]
            if args.benchmark and b != args.benchmark:
                continue
            data={c:pred[b,c] for c in CPUS}
            check(int(data["A"]["M2_cycles"]),int(r["cycles"]),b+" measured baseline")
            replay(b,ROOT/f"traces/spike/embench_1m/{b}.csv.gz",data)
    print("PASS: requested benchmark model replays; archived records were not modified.")


if __name__=="__main__":
    main()
