#!/usr/bin/env python3

import argparse
import csv
from collections import Counter
from functools import lru_cache
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "models"))

from architecture_config import get_architecture
from model_m1 import operand_wait
from rv32i_decoder import decode


# ============================================================
# Expected CoreMark results
# ============================================================

EXPECTED = {
    "A":  (198392, 132140, 198392, 132140),
    "C":  (198392, 132140, 198392, 132140),
    "C1": (941358, 875106, 941358, 875106),
    "C2": (1218874, 1152622, 1192982, 1126730),
    "C3": (2704806, 2638554, 2678914, 2612662),
}

N_EXPECTED = 7525289
B_EXPECTED = 2071918
T_EXPECTED = 1277230


@lru_cache(maxsize=65536)
def decoded(word):
    return decode(word)


# ============================================================
# Error decomposition
# ============================================================

def analyze(path, cpu):

    arch = get_architecture(cpu)

    assert arch.rf_wb_bypass, \
        "Use the original rho=1 configuration"

    # S0: Independent operand readiness (M1)
    @lru_cache(maxsize=None)
    def independent(stage, operands):

        return max(
            (
                operand_wait(arch, q, a, stage)
                for q, a in operands
            ),
            default=0
        )

    # Joint operand readiness
    @lru_cache(maxsize=None)
    def joint(stage, operands):

        for s in range(4):

            if all(
                arch.operand_ready(q, a+s, stage)
                and not arch.load_use_guard(q, a+s)
                for q, a in operands
            ):
                return s

        raise RuntimeError(
            "Joint readiness did not converge"
        )

    # rd -> (index, producer type, S2 EX, S3 EX)
    latest = {}

    c2 = c3 = 2

    sums = {
        k: [0] * 4
        for k in ("total", "branch", "nonbranch")
    }

    changes = {
        k: [Counter() for _ in range(4)]
        for k in ("branch", "nonbranch")
    }

    patterns = Counter()
    examples = {}

    n = b = t = 0
    start = stop = False
    stop_stalls = None

    # ========================================================
    # Stream instruction trace
    # ========================================================

    with open(
        path,
        encoding="utf-8-sig",
        newline=""
    ) as f:

        reader = csv.reader(f)

        assert next(reader) == [
            "index",
            "pc",
            "instr",
            "taken",
            "marker"
        ]

        for expected_index, row in enumerate(reader, 1):

            raw_i, pc, word, outcome, marker = row

            i = int(raw_i)

            assert i == expected_index

            d = decoded(int(word, 16))

            assert not d.requires_special_timing
            assert marker in ("NONE", "START", "STOP")

            if d.is_branch:

                assert outcome in ("0", "1")
                taken = outcome == "1"

            else:

                assert outcome == ""
                taken = None

            stage = arch.operand_use_stage(d)

            prods = [
                latest[r]
                for r in d.dependency_registers
                if r in latest
            ]

            # Static producer ages
            a0 = tuple(
                (q, min(3, i-j-1))
                for j, q, e2, e3 in prods
            )

            # Dynamic ages with data stalls only
            a2 = tuple(
                (q, min(3, c2-e2))
                for j, q, e2, e3 in prods
            )

            # Dynamic ages with data and control hazards
            a3 = tuple(
                (q, min(3, c3-e3))
                for j, q, e2, e3 in prods
            )

            # ------------------------------------------------
            # Four estimation methods
            # ------------------------------------------------

            s0 = independent(stage, a0)
            s1 = joint(stage, a0)
            s2 = joint(stage, a2)
            s3 = joint(stage, a3)

            ss = (s0, s1, s2, s3)

            delta = (
                s0-s1,
                s1-s2,
                s2-s3,
                s0-s3
            )

            # Update pipeline timing
            e2 = c2 + s2 + 1
            e3 = c3 + s3 + 1

            if d.writes_register:

                latest[d.rd] = (
                    i,
                    d.producer_type,
                    e2,
                    e3
                )

            c2 = e2
            c3 = e3 + arch.control_gap(d, taken)

            # ------------------------------------------------
            # ROI measurement
            # ------------------------------------------------

            if marker == "START":

                assert not start and not stop
                start = True

            elif marker == "STOP":

                assert start and not stop
                stop = True
                stop_stalls = ss
                break

            elif start:

                n += 1
                b += int(d.is_branch)
                t += int(taken is True)

                kind = (
                    "branch"
                    if d.is_branch
                    else "nonbranch"
                )

                for k in ("total", kind):

                    for j, s in enumerate(ss):

                        sums[k][j] += s

                for j, v in enumerate(delta):

                    changes[kind][j][v] += 1

                # Collect branch error patterns
                if d.is_branch and any(delta):

                    key = (
                        pc,
                        d.mnemonic,
                        a0,
                        a2,
                        a3,
                        ss
                    )

                    patterns[key] += 1

                    if key not in examples:

                        examples[key] = i

    # ========================================================
    # Verify trace
    # ========================================================

    assert start and stop, \
        "START/STOP markers required"

    assert (n, b, t) == (
        N_EXPECTED,
        B_EXPECTED,
        T_EXPECTED
    ), (n, b, t)

    print(
        f"\nCPU {cpu}: N={n:,} B={b:,} T={t:,}"
    )

    # ========================================================
    # Stall counts
    # ========================================================

    print(
        f"{'Metric':14s}"
        + "".join(
            f"{x:>12s}"
            for x in (
                "S0(M1)",
                "S1",
                "S2",
                "S3(M2)"
            )
        )
    )

    for k, v in sums.items():

        print(
            f"{k:14s}"
            + "".join(f"{x:12,d}" for x in v)
        )

    print(
        f"{'STOP':14s}"
        + "".join(
            f"{x:12,d}"
            for x in stop_stalls
        )
    )

    # ========================================================
    # Error contributions
    # ========================================================

    labels = (
        "Joint",
        "Data",
        "Control",
        "Net"
    )

    for kind in ("branch", "nonbranch"):

        print(
            f"\n{kind.upper()} "
            "ERROR CONTRIBUTIONS (cycles)"
        )

        print(
            f"{'Mechanism':12s}"
            f"{'Positive':>12s}"
            f"{'Negative':>12s}"
            f"{'Net':>12s}"
            f"{'N+':>12s}"
            f"{'N-':>12s}"
        )

        for label, h in zip(
            labels,
            changes[kind]
        ):

            pos = sum(
                v*k for v, k in h.items()
                if v > 0
            )

            neg = sum(
                v*k for v, k in h.items()
                if v < 0
            )

            np = sum(
                k for v, k in h.items()
                if v > 0
            )

            nn = sum(
                k for v, k in h.items()
                if v < 0
            )

            print(
                f"{label:12s}"
                f"{pos:12,d}"
                f"{neg:12,d}"
                f"{pos+neg:12,d}"
                f"{np:12,d}"
                f"{nn:12,d}"
            )

        print(
            "Net per-instruction histogram:",
            dict(sorted(changes[kind][3].items()))
        )

    # ========================================================
    # Validate original M1/M2 results
    # ========================================================

    observed = (
        sums["total"][0],
        sums["branch"][0],
        sums["total"][3],
        sums["branch"][3]
    )

    assert observed == EXPECTED[cpu], (
        cpu,
        observed,
        EXPECTED[cpu]
    )

    assert stop_stalls[0] == stop_stalls[3] == 0

    assert sum(
        k * (key[-1][0] - key[-1][3])
        for key, k in patterns.items()
    ) == sums["branch"][0] - sums["branch"][3]

    # ========================================================
    # Export branch error patterns
    # ========================================================

    output = Path(__file__).resolve().parent / "results" / f"coremark_m1_error_{cpu}.csv"

    with output.open("w", newline="") as f:

        w = csv.writer(f)

        w.writerow([
            "pc",
            "mnemonic",
            "static_ages",
            "data_only_ages",
            "full_ages",
            "S0",
            "S1",
            "S2",
            "S3",
            "count",
            "joint_error",
            "data_error",
            "control_error",
            "net_error",
            "example_index"
        ])

        for key, k in patterns.most_common():

            pc, mn, a0, a2, a3, ss = key

            s0, s1, s2, s3 = ss

            w.writerow([
                pc,
                mn,
                a0,
                a2,
                a3,
                *ss,
                k,
                k*(s0-s1),
                k*(s1-s2),
                k*(s2-s3),
                k*(s0-s3),
                examples[key]
            ])

    print(
        "PASS: M1/M2 totals reproduced. "
        f"Patterns: {output}",
        flush=True
    )


# ============================================================
# Main
# ============================================================

if __name__ == "__main__":

    p = argparse.ArgumentParser(
        description="CoreMark M1 error decomposition"
    )

    p.add_argument(
        "trace",
        nargs="?",
        default=str(ROOT / "traces/spike/coremark_iter10.csv")
    )

    p.add_argument(
        "--cpus",
        nargs="+",
        choices=tuple(EXPECTED),
        default=["C2", "C3"]
    )

    args = p.parse_args()

    for cpu in args.cpus:

        print(f"\nAnalyzing CPU {cpu}...", flush=True)

        analyze(args.trace, cpu)
