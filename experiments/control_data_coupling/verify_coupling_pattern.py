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


BENCHMARKS = {
    "aha-mont64": 114,
    "crc32": 0,
    "edn": 1095,
    "huffbench": 31832,
    "matmult-int": 6434,
    "minver": 5535,
    "nettle-aes": 238,
    "nettle-sha256": 12852,
    "nsichneu": 0,
    "picojpeg": 10101,
    "qrduino": 2316,
    "sglib-combined": 5710,
    "slre": 5880,
    "st": 277,
    "statemate": 0,
    "ud": 9204,
    "wikisort": 56555,
}

base = get_architecture("C2")

configs = {
    f"P{p}": replace(
        base,
        name=f"P{p}",
        branch_penalty=p,
        rf_wb_bypass=False
    )
    for p in (1, 2)
}


def verify_benchmark(name):

    path = (
        ROOT / "traces/spike/embench_1m"
        / f"{name}.csv"
    )

    trace = read_trace(path)
    w = measurement_window(trace)

    # Check the assumed effective operand readiness.
    for cfg in configs.values():
        for q in ("ALU", "LOAD", "LINK"):
            assert cfg.operand_ready(q, 2, "ID")
            assert not cfg.operand_ready(q, 2, "EX")
            assert cfg.operand_ready(q, 3, "ID")
            assert cfg.operand_ready(q, 3, "EX")

    p1 = model_m2.simulate_m2(trace, "P1")
    p2 = model_m2.simulate_m2(trace, "P2")

    prev1 = None
    prev2 = None

    K = 0
    delta = 0
    changed = 0
    mismatches = 0

    stop_K = 0
    stop_delta = 0
    outside_mismatches = 0
    taken = 0
    count = 0

    for i, (ev1, ev2) in enumerate(
        zip(p1, p2, strict=True)
    ):

        count += 1
        entry = trace[i]
        consumer = entry.instruction

        assert ev1.index == entry.index
        assert ev2.index == entry.index

        pattern = False

        if i >= 2:

            producer = trace[i - 2].instruction
            branch = trace[i - 1]

            pattern = (
                producer.writes_register
                and producer.rd != 0
                and prev2.gap == 0
                and branch.instruction.is_branch
                and branch.taken is True
                and prev1.stalls == 0
                and configs["P2"].operand_use_stage(
                    consumer
                ) == "EX"
                and producer.rd in
                    consumer.dependency_registers
            )

        predicted_extra = int(pattern)
        actual_extra = ev1.stalls - ev2.stalls

        mismatch = (
            predicted_extra != actual_extra
        )

        if w.start <= i < w.stop:

            K += predicted_extra
            delta += actual_extra
            changed += int(actual_extra != 0)
            mismatches += int(mismatch)
            taken += int(entry.taken is True)

        elif w.marker_mode and i == w.stop:

            stop_K = predicted_extra
            stop_delta = actual_extra
            outside_mismatches += int(mismatch)

        else:

            outside_mismatches += int(mismatch)

        if mismatch:

            print(
                "MISMATCH:",
                name,
                entry.index,
                f"PC=0x{entry.pc:08x}",
                consumer.mnemonic,
                f"Pattern={predicted_extra}",
                f"P1={ev1.stalls}",
                f"P2={ev2.stalls}"
            )

        prev2 = prev1
        prev1 = ev2

    assert count == w.stop + int(w.marker_mode)

    expected = BENCHMARKS[name]

    passed = (
        K == delta == changed == expected
        and mismatches == 0
        and outside_mismatches == 0
        and stop_K == stop_delta
    )

    print(
        f"{name:18} "
        f"{taken:10} "
        f"{K:9} "
        f"{delta:9} "
        f"{changed:9} "
        f"{stop_delta:6} "
        f"{mismatches + outside_mismatches:9} "
        f"{'PASS' if passed else 'FAIL'}",
        flush=True
    )

    return K, delta, passed


parser = argparse.ArgumentParser()
parser.add_argument(
    "benchmark",
    nargs="?",
    choices=tuple(BENCHMARKS)
)
args = parser.parse_args()

names = (
    [args.benchmark]
    if args.benchmark
    else list(BENCHMARKS)
)

original_get = model_m2.get_architecture
model_m2.get_architecture = lambda name: configs[name]

total_K = 0
total_delta = 0
passed_count = 0

try:

    print(
        f"{'Benchmark':18} "
        f"{'Taken':>10} "
        f"{'K':>9} "
        f"{'DeltaS':>9} "
        f"{'Changed':>9} "
        f"{'StopD':>6} "
        f"{'Mismatch':>9} "
        "Status"
    )

    print("=" * 90)

    for name in names:

        K, delta, passed = verify_benchmark(name)

        total_K += K
        total_delta += delta
        passed_count += int(passed)

    print("=" * 90)
    print("Total K:", total_K)
    print("Total delta stalls:", total_delta)
    print(
        f"PATTERN VALIDATION: "
        f"{passed_count}/{len(names)} PASS"
    )

finally:

    model_m2.get_architecture = original_get

if passed_count != len(names):
    raise SystemExit(1)

