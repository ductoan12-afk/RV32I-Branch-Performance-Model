import argparse
from dataclasses import replace
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "models"))

import model_m2
from architecture_config import get_architecture
from trace_reader import read_trace
from model_m0 import measurement_window


parser = argparse.ArgumentParser()
parser.add_argument("benchmark")
args = parser.parse_args()

path = (
    ROOT / "traces/spike/embench_1m"
    / f"{args.benchmark}.csv"
)

trace = read_trace(path)
w = measurement_window(trace)

base = get_architecture("C2")
original_get = model_m2.get_architecture

penalties = (1, 2, 3)
end = w.stop + int(w.marker_mode)

print("Benchmark:", args.benchmark)
print("ROI instructions:", w.stop - w.start)
print("Base architecture:", base)

try:
    for bypass in (True, False):

        configs = {
            f"P{p}": replace(
                base,
                name=f"P{p}",
                branch_penalty=p,
                rf_wb_bypass=bypass
            )
            for p in penalties
        }

        model_m2.get_architecture = (
            lambda name: configs[name]
        )

        print("\n" + "=" * 75)
        print("RF_WB_BYPASS =", bypass)
        print("=" * 75)

        totals = [0, 0, 0]
        branches = [0, 0, 0]
        stops = [0, 0, 0]

        changed12 = 0
        changed23 = 0
        examples = []

        generators = [
            model_m2.simulate_m2(trace, f"P{p}")
            for p in penalties
        ]

        count = 0

        for i, events in enumerate(
            zip(*generators, strict=True)
        ):
            count += 1

            entry = trace[i]
            stalls = [ev.stalls for ev in events]

            assert all(
                ev.index == entry.index
                for ev in events
            )

            if w.start <= i < w.stop:

                for k in range(3):
                    totals[k] += stalls[k]

                    if entry.instruction.is_branch:
                        branches[k] += stalls[k]

                changed12 += int(stalls[0] != stalls[1])
                changed23 += int(stalls[1] != stalls[2])

                if len(set(stalls)) > 1:
                    if len(examples) < 10:
                        examples.append((
                            entry.index,
                            f"0x{entry.pc:08x}",
                            entry.instruction.mnemonic,
                            *stalls
                        ))

            elif w.marker_mode and i == w.stop:
                stops = stalls

        assert count == end

        print(
            f"{'Penalty':>8}"
            f"{'TotalS':>12}"
            f"{'BranchS':>12}"
            f"{'NonBranchS':>14}"
            f"{'StopS':>10}"
        )

        for k, p in enumerate(penalties):
            print(
                f"{p:>8}"
                f"{totals[k]:>12}"
                f"{branches[k]:>12}"
                f"{totals[k]-branches[k]:>14}"
                f"{stops[k]:>10}"
            )

        print("\nDelta total stalls:")
        print("P1 - P2:", totals[0] - totals[1])
        print("P2 - P3:", totals[1] - totals[2])

        print("\nInstructions with changed stalls:")
        print("P1 vs P2:", changed12)
        print("P2 vs P3:", changed23)

        print("\nFirst differing instructions:")

        for row in examples:
            print(*row)

        if not examples:
            print("None")

finally:
    model_m2.get_architecture = original_get

