import unittest

from fractions import Fraction
from timing_analysis import analyze_timing


class TimingTests(unittest.TestCase):

    def test_equal_frequency(self):

        r = analyze_timing(
            100, 90, 20, 10, 100, 100
        )

        self.assertEqual(
            r.speedup,
            Fraction(10, 9)
        )

        self.assertEqual(
            r.target_us,
            Fraction(9, 10)
        )

        self.assertEqual(
            r.status,
            "FASTER"
        )

    def test_lower_cycles_but_slower(self):

        r = analyze_timing(
            100, 90, 20, 10, 100, 80
        )

        self.assertEqual(
            r.speedup,
            Fraction(8, 9)
        )

        self.assertEqual(
            r.status,
            "SLOWER"
        )

    def test_break_even(self):

        r = analyze_timing(
            100, 90, 20, 10, 100, 90
        )

        self.assertEqual(r.break_even_mhz, 90)
        self.assertEqual(r.speedup, 1)
        self.assertEqual(r.stall_limit, 10)
        self.assertEqual(r.max_integer_delta, 9)
        self.assertEqual(r.status, "EQUAL")

    def test_unknown_frequency(self):

        r = analyze_timing(
            8, 10, 0, 2, 137
        )

        self.assertEqual(
            r.break_even_mhz,
            Fraction(685, 4)
        )

        self.assertIsNone(r.speedup)
        self.assertEqual(r.status, "UNKNOWN")

    def test_negative_budget(self):

        r = analyze_timing(
            100, 95, 5, 0, 100, 90
        )

        self.assertEqual(r.stall_limit, -5)
        self.assertEqual(r.max_integer_delta, -6)
        self.assertEqual(r.status, "SLOWER")

    def test_fractional_budget(self):

        r = analyze_timing(
            100, 90, 20, 10, 100, "90.5"
        )

        self.assertEqual(
            r.stall_limit,
            Fraction(21, 2)
        )

        self.assertEqual(r.max_integer_delta, 10)
        self.assertEqual(r.status, "FASTER")

    def test_identity(self):

        r = analyze_timing(
            100, 100, 0, 0, 137, 137
        )

        self.assertEqual(r.speedup, 1)
        self.assertEqual(r.status, "EQUAL")

    def test_invalid_inputs(self):

        for args in (

            (100, 90, 20, 0, 100, 90),
            (0, 0, 0, 0, 100, 90),
            (100, 90, 20, 10, 0, 90),
            (100, 90, 20, 10, 100, -1),
            (100, 90, 20, 10, 100, "nan"),

        ):

            with self.assertRaises(ValueError):

                analyze_timing(*args)


if __name__ == "__main__":

    unittest.main()
