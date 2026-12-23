import tempfile
import unittest

from pathlib import Path
from trace_reader import read_trace


class TraceTests(unittest.TestCase):

    def load(self, rows):

        with tempfile.TemporaryDirectory() as tmp:

            p = Path(tmp) / "trace.csv"

            p.write_text(
                "index,pc,instr,taken,marker\n" + rows,
                encoding="utf-8"
            )

            return read_trace(p)

    def test_dependencies(self):

        t = self.load(
            "1,0,002082B3,,NONE\n"
            "2,4,40418333,,NONE\n"
            "3,8,00628463,0,NONE\n"
            "4,C,00500313,,NONE\n"
        )

        self.assertEqual(
            t[2].instruction.dependency_registers,
            (5, 6)
        )

        self.assertEqual(
            t[3].instruction.dependency_registers,
            ()
        )

    def test_taken_target(self):

        t = self.load(
            "1,0,00628463,1,NONE\n"
            "2,8,00000013,,NONE\n"
        )

        self.assertIs(t[0].taken, True)

    def test_taken_plus4(self):

        t = self.load(
            "1,0,00000263,1,NONE\n"
            "2,4,00000013,,NONE\n"
        )

        self.assertIs(t[0].taken, True)

    def test_missing_outcome(self):

        with self.assertRaises(ValueError):

            self.load(
                "1,0,00628463,,NONE\n"
            )

    def test_wrong_pc(self):

        with self.assertRaises(ValueError):

            self.load(
                "1,0,00628463,1,NONE\n"
                "2,4,00000013,,NONE\n"
            )

    def test_marker_pair(self):

        t = self.load(
            "1,0,00552023,,START\n"
            "2,4,00000013,,NONE\n"
            "3,8,00552023,,STOP\n"
        )

        self.assertEqual(
            [e.marker for e in t],
            ["START", "NONE", "STOP"]
        )

        with self.assertRaises(ValueError):

            self.load(
                "1,0,00552023,,START\n"
            )

    def test_bad_index(self):

        with self.assertRaises(ValueError):

            self.load(
                "2,0,00000013,,NONE\n"
            )

    def test_special_timing(self):

        with self.assertRaises(ValueError):

            self.load(
                "1,0,0000100F,,NONE\n"
            )


if __name__ == "__main__":
    unittest.main()
