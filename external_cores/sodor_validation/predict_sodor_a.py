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

BENCHMARKS = [
    "aha-mont64",
    "crc32",
    "edn",
    "huffbench",
    "matmult-int",
    "minver",
    "nettle-aes",
    "nettle-sha256",
    "nsichneu",
    "picojpeg",
    "qrduino",
    "sglib-combined",
    "slre",
    "st",
    "statemate",
    "ud",
    "wikisort",
]

arch = replace(
    get_architecture("A"),
    name="SODOR_A",
    branch_penalty=2,
    jump_penalty=2
)

model_m2.get_architecture = lambda name: (
    arch if name == "SODOR_A"
    else get_architecture(name)
)

output = Path("benchmark_results/sodor_a_predictions.csv")

fields = [
    "benchmark",
    "retired",
    "branches",
    "taken",
    "jumps",
    "total_stall",
    "branch_stall",
    "stop_stall",
    "cycles",
    "cpi"
]

with output.open("w", newline="") as f:

    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()

    for name in BENCHMARKS:

        trace = read_trace(
            ROOT / "traces/spike/embench_1m" /
            f"{name}.csv"
        )

        w = measurement_window(trace)
        roi = trace[w.start:w.stop]

        n = len(roi)

        b = sum(
            x.instruction.is_branch for x in roi
        )

        t = sum(
            x.taken is True for x in roi
        )

        j = sum(
            x.instruction.is_jump for x in roi
        )

        s = model_m2.estimate_stalls_m2(
            trace, "SODOR_A"
        )

        cycles = n + 2*t + 2*j + s.total + s.stop

        writer.writerow({
            "benchmark": name,
            "retired": n,
            "branches": b,
            "taken": t,
            "jumps": j,
            "total_stall": s.total,
            "branch_stall": s.branch,
            "stop_stall": s.stop,
            "cycles": cycles,
            "cpi": f"{cycles/n:.9f}"
        })

        f.flush()

        print(
            f"{name:18s} "
            f"N={n:9d} "
            f"C={cycles:9d} "
            f"S={s.total:7d} "
            f"BS={s.branch:7d}",
            flush=True
        )

        del roi
        del trace

print("\nALL 17 PREDICTIONS COMPLETED")
print(output)
