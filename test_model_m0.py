import unittest

from trace_reader import TraceEntry
from rv32i_decoder import decode
from model_m0 import predict_m0


def entry(i, word, taken=None, marker="NONE"):

    return TraceEntry(
        i,
        4 * (i - 1),
        decode(word),
        taken,
        marker
    )


NOP = 0x00000013

# BEQ x0,x0,+4: Taken
BEQ = 0x00000263

# BNE x0,x0,+4: Not Taken
BNE = 0x00001263

SW = 0x00552023


class M0Tests(unittest.TestCase):

    def test_taken(self):

        t = [
            entry(1, BEQ, True),
            entry(2, NOP)
        ]

        for cpu in ("C", "C1", "C2", "C3"):

            r = predict_m0(t, 9, cpu)

            self.assertEqual(
                (
                    r.taken_eff,
                    r.saved_cycles,
                    r.predicted_cycles
                ),
                (1, 1, 8)
            )

    def test_not_taken(self):

        t = [
            entry(1, BNE, False),
            entry(2, NOP)
        ]

        self.assertEqual(
            predict_m0(t, 6, "C2").predicted_cycles,
            6
        )

    def test_last_taken(self):

        t = [
            entry(1, NOP),
            entry(2, BEQ, True)
        ]

        r = predict_m0(t, 6, "C")

        self.assertEqual(
            (
                r.taken,
                r.taken_eff,
                r.predicted_cycles
            ),
            (1, 0, 6)
        )

    def test_marker_window(self):

        t = [
            entry(1, BEQ, True),
            entry(2, SW, marker="START"),
            entry(3, NOP),
            entry(4, BEQ, True),
            entry(5, SW, marker="STOP"),
            entry(6, BEQ, True)
        ]

        r = predict_m0(t, 5, "C")

        self.assertEqual(
            (
                r.retired,
                r.branches,
                r.taken_eff,
                r.predicted_cycles
            ),
            (2, 1, 1, 4)
        )

    def test_baseline_identity(self):

        t = [
            entry(1, BEQ, True),
            entry(2, NOP)
        ]

        r = predict_m0(t, 9, "A")

        self.assertEqual(r.predicted_cycles, 9)
        self.assertEqual(r.predicted_cpi, 4.5)

    def test_empty_window(self):

        with self.assertRaises(ValueError):

            predict_m0([], 0, "C")

        with self.assertRaises(ValueError):

            predict_m0(
                [
                    entry(1, SW, marker="START"),
                    entry(2, SW, marker="STOP")
                ],
                2,
                "C"
            )

    def test_invalid_cycles(self):

        t = [
            entry(1, BEQ, True),
            entry(2, NOP)
        ]

        for n in (1, 2, 9.0, True):

            with self.assertRaises(ValueError):

                predict_m0(t, n, "C")


if __name__ == "__main__":
    unittest.main()
