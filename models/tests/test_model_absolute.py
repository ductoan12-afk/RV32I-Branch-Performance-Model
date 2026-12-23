import unittest

from dataclasses import replace

from architecture_config import ARCHITECTURES
from rv32i_decoder import decode
from trace_reader import TraceEntry
from model_absolute import predict_absolute


NOP = 0x00000013
ADD = 0x002082B3
SUB = 0x40418333
DUAL = 0x00628463
LW = 0x00052283
DEP = 0x00128313
BEQ = 0x00028263
TAKEN = 0x00000463
JAL = 0x0080006F
SW = 0x00552023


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

        pc += (
            d.immediate
            if taken or d.mnemonic == "JAL"
            else 4
        )

    return t


def with_markers(t, start, stop):

    t[start] = replace(
        t[start],
        marker="START"
    )

    t[stop] = replace(
        t[stop],
        marker="STOP"
    )

    return t


class AbsoluteTests(unittest.TestCase):

    def test_startup(self):

        t = trace_of(NOP, NOP)

        for c in ARCHITECTURES:

            self.assertEqual(
                predict_absolute(
                    t, c, 4
                ).predicted_cycles,
                6
            )

            self.assertEqual(
                predict_absolute(
                    t, c, 6
                ).predicted_cycles,
                8
            )

    def test_missing_startup(self):

        for b in (None, -1, True, 4.5):

            with self.assertRaises(ValueError):

                predict_absolute(
                    trace_of(NOP),
                    "A",
                    b
                )

    def test_dual_dependency(self):

        t = trace_of(
            ADD, SUB, DUAL, NOP
        )

        self.assertEqual(
            tuple(
                predict_absolute(
                    t, c, 4
                ).predicted_cycles

                for c in ARCHITECTURES
            ),
            (8, 8, 9, 10, 10, 8, 8, 10, 9, 10)
        )

    def test_data_masking(self):

        t = trace_of(
            LW, DEP, BEQ, NOP
        )

        for c in ARCHITECTURES:

            r = predict_absolute(t, c, 4)

            self.assertEqual(
                (
                    r.stalls.total,
                    r.control_cycles,
                    r.predicted_cycles
                ),
                (2, 0, 10) if c == "A_RF4" else (1, 0, 9)
            )

    def test_control_and_last_instruction(self):

        for word in (TAKEN, JAL):

            for c in ARCHITECTURES:

                r = predict_absolute(
                    trace_of(word, NOP),
                    c,
                    4
                )

                gap = (
                    3
                    if c in ("A", "A_RF4") or word == JAL
                    else 2
                )

                self.assertEqual(
                    (
                        r.control_cycles,
                        r.predicted_cycles
                    ),
                    (gap, 6 + gap)
                )

                r = predict_absolute(
                    trace_of(NOP, word),
                    c,
                    4
                )

                self.assertEqual(
                    (
                        r.control_cycles,
                        r.predicted_cycles
                    ),
                    (0, 6)
                )

    def test_marker_last_taken(self):

        t = with_markers(
            trace_of(SW, TAKEN, SW),
            0,
            2
        )

        for c in ARCHITECTURES:

            r = predict_absolute(t, c)

            gap = 3 if c in ("A", "A_RF4") else 2

            self.assertEqual(
                (
                    r.retired,
                    r.startup,
                    r.control_cycles,
                    r.predicted_cycles
                ),
                (1, 0, gap, 1 + gap)
            )

    def test_marker_stop_stall(self):

        t = with_markers(
            trace_of(
                ADD, SW, BEQ, LW, SW
            ),
            1,
            4
        )

        r = predict_absolute(t, "C2")

        self.assertEqual(
            (
                r.retired,
                r.stalls.total,
                r.stalls.branch,
                r.stalls.stop,
                r.predicted_cycles
            ),
            (2, 1, 1, 1, 4)
        )

        self.assertEqual(
            predict_absolute(
                t, "A"
            ).predicted_cycles,
            3
        )

    def test_marker_prefix_and_startup(self):

        t = with_markers(
            trace_of(
                TAKEN, LW, SW, BEQ, NOP, SW
            ),
            2,
            5
        )

        for c in ARCHITECTURES:

            r = predict_absolute(t, c)

            self.assertEqual(
                (
                    r.stalls.total,
                    r.stalls.stop,
                    r.control_cycles,
                    r.predicted_cycles
                ),
                (1, 0, 0, 3) if c == "A_RF4" else (0, 0, 0, 2)
            )

        with self.assertRaises(ValueError):

            predict_absolute(t, "A", 4)


if __name__ == "__main__":

    unittest.main()
