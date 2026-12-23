import unittest

from dataclasses import replace
from rv32i_decoder import decode
from trace_reader import TraceEntry

from architecture_config import ARCHITECTURES

from model_m2 import (
    simulate_m2,
    estimate_stalls_m2,
    predict_m2
)


NOP = 0x00000013

ADD = 0x002082B3
SUB = 0x40418333
LW = 0x00052283

BEQ = 0x00028263
DUAL = 0x00628463

SW = 0x00552023
DEP = 0x00128313

TAKEN = 0x00000463
NT = 0x00001463


def trace_of(*words):

    t = []
    pc = 0

    for i, word in enumerate(words):

        d = decode(word)

        taken = (
            word == TAKEN
        ) if d.is_branch else None

        t.append(
            TraceEntry(
                i + 1,
                pc,
                d,
                taken
            )
        )

        pc += d.immediate if taken else 4

    return t


def totals(t):

    return tuple(
        estimate_stalls_m2(t, c).total
        for c in ARCHITECTURES
    )


class M2Tests(unittest.TestCase):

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

                self.assertEqual(
                    totals(
                        trace_of(
                            word,
                            *([NOP] * distance),
                            BEQ
                        )
                    ),
                    row
                )

    def test_dual_dependency(self):

        t = trace_of(
            ADD, SUB, DUAL, NOP
        )

        self.assertEqual(
            totals(t),
            (0, 0, 1, 2, 2, 0, 0, 2, 1, 2)
        )

        ev = list(
            simulate_m2(t, "C2")
        )

        self.assertEqual(
            (
                ev[2].id_cycle,
                ev[2].stalls,
                ev[2].ex_cycle
            ),
            (4, 2, 7)
        )

        self.assertEqual(
            ev[3].id_cycle,
            7
        )

        self.assertEqual(
            predict_m2(t, 8, "C2").predicted_cycles,
            10
        )

    def test_data_masking(self):

        t = trace_of(
            LW, DEP, BEQ, NOP
        )

        self.assertEqual(
            totals(t),
            (1, 1, 1, 1, 1, 2, 1, 1, 1, 1)
        )

        s = estimate_stalls_m2(t, "C2")

        self.assertEqual(
            (s.total, s.branch),
            (1, 0)
        )

        self.assertEqual(
            predict_m2(t, 9, "C2").predicted_cycles,
            9
        )

    def test_control_masking(self):

        nt = trace_of(
            ADD, NT, BEQ, NOP
        )

        tk = trace_of(
            ADD, TAKEN, BEQ, NOP
        )

        self.assertEqual(
            totals(nt),
            (0, 0, 0, 1, 1, 0, 0, 1, 0, 1)
        )

        self.assertEqual(
            totals(tk),
            (0, 0, 0, 0, 0, 0, 0, 0, 0, 0)
        )

        self.assertEqual(
            predict_m2(tk, 11, "C2").predicted_cycles,
            10
        )

    def test_newest_writer(self):

        t = trace_of(
            ADD, LW, BEQ
        )

        self.assertEqual(
            totals(t),
            (1, 1, 1, 2, 2, 1, 1, 2, 1, 2)
        )

        t = trace_of(
            LW, ADD, BEQ
        )

        self.assertEqual(
            totals(t),
            (0, 0, 1, 0, 2, 0, 0, 2, 1, 0)
        )

    def test_false_dependency_and_x0(self):

        self.assertEqual(
            totals(
                trace_of(LW, 0x00500313)
            ),
            (0,) * 10
        )

        self.assertEqual(
            totals(
                trace_of(0x00052003, NT)
            ),
            (0,) * 10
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

        s = estimate_stalls_m2(t, "C2")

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
            predict_m2(t, 3, "C2").predicted_cycles,
            4
        )

    def test_marker_warmup(self):

        t = trace_of(
            LW, SW, BEQ, NOP, SW
        )

        t[1] = replace(
            t[1],
            marker="START"
        )

        t[4] = replace(
            t[4],
            marker="STOP"
        )

        ev = list(
            simulate_m2(t, "C2")
        )

        self.assertEqual(
            (
                ev[1].stalls,
                ev[2].id_cycle,
                ev[2].stalls
            ),
            (1, 5, 0)
        )

        self.assertEqual(
            estimate_stalls_m2(t, "C2").cycle_cost,
            0
        )

    def test_taken_and_last_branch(self):

        t = trace_of(
            TAKEN, NOP
        )

        self.assertEqual(
            predict_m2(t, 9, "A").predicted_cycles,
            9
        )

        self.assertEqual(
            predict_m2(t, 9, "C2").predicted_cycles,
            8
        )

        t = trace_of(
            NOP, TAKEN
        )

        self.assertEqual(
            predict_m2(t, 6, "C2").predicted_cycles,
            6
        )

    def test_mixed_trace(self):

        t = trace_of(
            ADD,
            SUB,
            DUAL,
            0x00052383,
            0x00B38433,
            TAKEN,
            0x00040263
        )

        self.assertEqual(
            estimate_stalls_m2(t, "A").total,
            1
        )

        self.assertEqual(
            estimate_stalls_m2(t, "C2").total,
            3
        )

        self.assertEqual(
            predict_m2(t, 15, "C2").predicted_cycles,
            16
        )


if __name__ == "__main__":

    unittest.main()
