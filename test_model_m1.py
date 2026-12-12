import unittest

from dataclasses import replace

from rv32i_decoder import decode
from trace_reader import TraceEntry

from architecture_config import ARCHITECTURES

from model_m1 import (
    estimate_stalls_m1,
    predict_m1
)


NOP = 0x00000013

ADD = 0x002082B3
SUB = 0x40418333

LW = 0x00052283

BEQ = 0x00028263
DUAL = 0x00628463

SW = 0x00552023


def trace_of(*words):

    result = []

    for i, word in enumerate(words):

        d = decode(word)

        result.append(
            TraceEntry(
                i + 1,
                i * 4,
                d,
                False if d.is_branch else None
            )
        )

    return result


class M1Tests(unittest.TestCase):

    def test_isolated_dependencies(self):

        expected = {

            ADD: [
                (0, 0, 1, 0, 2, 0, 0, 2, 1, 0),
                (0, 0, 0, 1, 1, 0, 0, 1, 0, 1),
                (0, 0, 0, 0, 0, 1, 0, 0, 0, 0)
            ],

            LW: [
                (1, 1, 1, 2, 2, 1, 1, 2, 1, 2),
                (0, 0, 0, 1, 1, 0, 0, 1, 0, 1),
                (0, 0, 0, 0, 0, 1, 0, 0, 0, 0)
            ]
        }

        for word, rows in expected.items():

            for distance, row in enumerate(rows):

                t = trace_of(
                    word,
                    *([NOP] * distance),
                    BEQ
                )

                actual = tuple(
                    estimate_stalls_m1(t, c).total
                    for c in ARCHITECTURES
                )

                self.assertEqual(actual, row)

    def test_dual_dependency(self):

        t = trace_of(
            ADD, SUB, DUAL, NOP
        )

        self.assertEqual(
            tuple(
                estimate_stalls_m1(t, c).total
                for c in ARCHITECTURES
            ),
            (0, 0, 1, 1, 2, 0, 0, 2, 1, 1)
        )

        self.assertEqual(
            predict_m1(t, 8, "C2").predicted_cycles,
            9
        )

    def test_nonbranch_load_use(self):

        # LW x5,0(x10)
        # ADDI x6,x5,1

        t = trace_of(
            LW,
            0x00128313
        )

        for c in ARCHITECTURES:

            s = estimate_stalls_m1(t, c)

            self.assertEqual(
                (s.total, s.branch),
                (1, 0)
            )

    def test_false_dependency_and_x0(self):

        # LW x5,0(x10)
        # ADDI x6,x0,5

        t = trace_of(
            LW,
            0x00500313
        )

        self.assertEqual(
            estimate_stalls_m1(t, "C3").total,
            0
        )

        # LW x0,0(x10)
        # BNE x0,x0,+4

        t = trace_of(
            0x00052003,
            0x00001263
        )

        self.assertEqual(
            estimate_stalls_m1(t, "C3").total,
            0
        )

    def test_latest_writer(self):

        # Both LW and ADD write x5.
        # BEQ must depend on ADD, not LW.

        t = trace_of(
            LW, ADD, BEQ
        )

        self.assertEqual(
            estimate_stalls_m1(t, "C").total,
            0
        )

        self.assertEqual(
            estimate_stalls_m1(t, "C1").total,
            1
        )

    def test_marker_boundary(self):

        t = trace_of(
            ADD, SW, BEQ, LW, SW
        )

        t[1] = replace(
            t[1],
            marker="START"
        )

        t[4] = replace(
            t[4],
            marker="STOP"
        )

        s = estimate_stalls_m1(t, "C2")

        self.assertEqual(
            (
                s.total,
                s.branch,
                s.stop,
                s.cycle_cost
            ),
            (1, 1, 1, 2)
        )

        self.assertEqual(
            predict_m1(t, 3, "C2").predicted_cycles,
            4
        )

    def test_taken_and_identity(self):

        t = trace_of(
            0x00000263,
            NOP
        )

        t[0] = replace(
            t[0],
            taken=True
        )

        self.assertEqual(
            predict_m1(t, 9, "A").predicted_cycles,
            9
        )

        self.assertEqual(
            predict_m1(t, 9, "C2").predicted_cycles,
            8
        )

    def test_static_limitation(self):

        # LW x5,0(x10)
        # ADDI x6,x5,1
        # BEQ x5,x0,+4

        t = trace_of(
            LW,
            0x00128313,
            BEQ
        )

        s = estimate_stalls_m1(t, "C2")

        self.assertEqual(
            (s.total, s.branch),
            (2, 1)
        )


if __name__ == "__main__":

    unittest.main()
