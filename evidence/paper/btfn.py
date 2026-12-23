"""Reproduce the first-order BTFN analysis (submitted manuscript Section VI-I / Table VI)."""
import csv
import gzip
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

def count(path):
    """Count only conditional branches in the START/STOP ROI."""
    branches = taken = wrong = backward_not_taken = 0
    active = started = stopped = False
    with gzip.open(path, "rt", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            if row["marker"] == "START":
                assert not started
                active = started = True
                continue
            if row["marker"] == "STOP":
                assert active
                stopped = True
                break
            if not active:
                continue
            word = int(row["instr"], 16)
            if word & 0x7f != 0x63:
                continue
            assert row["taken"] in ("0", "1")
            actual = row["taken"] == "1"
            predicted = bool(word & 0x80000000)
            branches += 1
            taken += actual
            wrong += actual != predicted
            backward_not_taken += predicted and not actual
    assert started and stopped, path
    return branches, taken, wrong, backward_not_taken

def adjusted(cycles, taken, wrong, backward_not_taken, gap):
    correctly_taken = taken - (wrong - backward_not_taken)
    return cycles - gap*taken + 2*correctly_taken + gap*wrong

def main():
    b,t,m,n = count(ROOT / "traces/spike/coremark_iter10.csv.gz")
    assert (b,t,m,n) == (2071918,1277230,531569,149918)
    print("CoreMark:", b,t,m,n, "mispredictions/taken =", m/t)
    with (ROOT / "experiments/coremark/results/coremark_iter10_results.csv").open() as f:
        cores = list(csv.DictReader(f))
    for r in cores:
        c=adjusted(int(r["fpga_cycles"]),t,m,n,3 if r["cpu"]=="A" else 2)
        print(r["cpu"], c, f'{c/int(r["frequency_mhz"])/1000:.2f} ms')
    total_m = total_t = 0
    with (ROOT / "experiments/embench_1m/results/cpu_a_measured.csv").open() as f:
        for r in csv.DictReader(f):
            b,t,m,n = count(ROOT / "traces/spike/embench_1m" / (r["benchmark"]+".csv.gz"))
            assert (b,t)==(int(r["branches"]),int(r["taken"]))
            total_m += m
            total_t += t
            print(r["benchmark"], b,t,m,n, f"{100*m/t:.2f}%")
    print("Embench aggregate", f"{100*total_m/total_t:.2f}%")

if __name__ == "__main__":
    main()
