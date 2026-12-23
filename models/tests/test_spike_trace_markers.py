
import csv
import io
import tempfile
import unittest

from pathlib import Path
from contextlib import redirect_stdout

from spike_trace_extractor import (
    detect_marker,
    extract_trace,
)


BASE = 0x80000000

NOP = 0x00000013

SW_START = 0x00D62A23
SW_STOP = 0x00E62A23

START_TAIL = " mem 0x10000014 0x00000001"
STOP_TAIL = " mem 0x10000014 0x00000002"

# BEQ x0, x0, +4: always taken.
BEQ_T = 0x00000263

# BNE x0, x0, +4: always not taken.
BNE_NT = 0x00001263


def commit(pc, instr, tail=""):

    return (
        f"core   0: 3 "
        f"0x{pc:08x} "
        f"(0x{instr:08x})"
        f"{tail}\n"
    )


def prefix():

    return [
        (0x10000637, " x12 0x10000000"),
        (0x00100693, " x13 0x00000001"),
        (0x00200713, " x14 0x00000002"),
    ]


START = (SW_START, START_TAIL)
STOP = (SW_STOP, STOP_TAIL)


class TestSpikeTraceMarkers(unittest.TestCase):

    def setUp(self):

        self.tempdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tempdir.name)

        self.raw = self.root / "raw.log"
        self.output = self.root / "trace.csv"

    def tearDown(self):

        self.tempdir.cleanup()

    def run_extractor(self, instructions):

        program = prefix() + instructions

        lines = [
            commit(BASE + 4 * i, instr, tail)
            for i, (instr, tail) in enumerate(program)
        ]

        stop_pc = BASE + 4 * len(program)

        # Terminal loop, excluded from trace.
        lines.append(
            commit(stop_pc, 0x0000006F)
        )

        self.raw.write_text(
            "".join(lines),
            encoding="utf-8",
        )

        stdout = io.StringIO()

        with redirect_stdout(stdout):

            extract_trace(
                self.raw,
                self.output,
                BASE,
                stop_pc,
                hart=0,
                markers=True,
            )

        with self.output.open(
            newline="",
            encoding="utf-8",
        ) as f:

            rows = list(csv.DictReader(f))

        return rows, stdout.getvalue()

    def assert_failed(self, instructions, message):

        with self.assertRaisesRegex(
            ValueError, message
        ):

            self.run_extractor(instructions)

        self.assertFalse(self.output.exists())

        self.assertFalse(
            self.root.joinpath("trace.csv.tmp").exists()
        )

    # ========================================================
    # TEST 01: START AND STOP DETECTION
    # ========================================================

    def test_01_marker_detection(self):

        self.assertEqual(
            detect_marker(SW_START, START_TAIL),
            "START",
        )

        self.assertEqual(
            detect_marker(SW_STOP, STOP_TAIL),
            "STOP",
        )

    # ========================================================
    # TEST 02: INVALID INSTRUCTION TYPE
    # ========================================================

    def test_02_wrong_instruction_type(self):

        sb = SW_START & ~(0x7 << 12)

        sh = sb | (0x1 << 12)

        lw = 0x00052403

        for instr in (sb, sh, lw, NOP):

            with self.subTest(instr=hex(instr)):

                self.assertEqual(
                    detect_marker(instr, START_TAIL),
                    "NONE",
                )

    # ========================================================
    # TEST 03: INVALID ADDRESS OR VALUE
    # ========================================================

    def test_03_wrong_address_or_value(self):

        cases = [
            " mem 0x10000010 0x00000001",
            " mem 0x10000018 0x00000002",
            " mem 0x10000014 0x00000000",
            " mem 0x10000014 0x00000003",
            " mem 0x10000014",
            "",
        ]

        for tail in cases:

            with self.subTest(tail=tail):

                self.assertEqual(
                    detect_marker(SW_START, tail),
                    "NONE",
                )

    # ========================================================
    # TEST 04: PREFIX / ROI / SUFFIX
    # ========================================================

    def test_04_complete_roi(self):

        rows, summary = self.run_extractor([
            START,
            (NOP, ""),
            (NOP, ""),
            STOP,
            (NOP, ""),
        ])

        self.assertEqual(len(rows), 8)

        self.assertEqual(
            [r["marker"] for r in rows],
            [
                "NONE",
                "NONE",
                "NONE",
                "START",
                "NONE",
                "NONE",
                "STOP",
                "NONE",
            ],
        )

        self.assertIn("Trace entries : 8", summary)
        self.assertIn("Prefix        : 3", summary)
        self.assertIn("Suffix        : 1", summary)
        self.assertIn("Retired       : 2", summary)
        self.assertIn("START markers : 1", summary)
        self.assertIn("STOP markers  : 1", summary)

    # ========================================================
    # TEST 05: BRANCH ACCOUNTING WITHIN ROI ONLY
    # ========================================================

    def test_05_roi_branch_accounting(self):

        rows, summary = self.run_extractor([

            # Prefix branch: excluded.
            (BEQ_T, ""),

            START,

            # Two branches inside ROI.
            (BEQ_T, ""),
            (BNE_NT, ""),

            STOP,

            # Suffix branch: excluded.
            (BEQ_T, ""),
        ])

        self.assertEqual(len(rows), 9)

        outcomes = [
            r["taken"]
            for r in rows
            if r["taken"] != ""
        ]

        self.assertEqual(
            outcomes,
            ["1", "1", "0", "1"],
        )

        self.assertIn("Prefix        : 4", summary)
        self.assertIn("Suffix        : 1", summary)

        self.assertIn("Retired       : 2", summary)
        self.assertIn("Branches      : 2", summary)
        self.assertIn("Taken         : 1", summary)
        self.assertIn("Not taken     : 1", summary)

    # ========================================================
    # TEST 06: MISSING START
    # ========================================================

    def test_06_missing_start(self):

        self.assert_failed(
            [(NOP, "")],
            "Expected exactly one START marker",
        )

    # ========================================================
    # TEST 07: MISSING STOP
    # ========================================================

    def test_07_missing_stop(self):

        self.assert_failed(
            [
                START,
                (NOP, ""),
            ],
            "Expected exactly one STOP marker",
        )

    # ========================================================
    # TEST 08: DUPLICATE START
    # ========================================================

    def test_08_duplicate_start(self):

        self.assert_failed(
            [
                START,
                (NOP, ""),
                START,
                STOP,
            ],
            "Duplicate START marker",
        )

    # ========================================================
    # TEST 09: INVALID STOP ORDER
    # ========================================================

    def test_09_invalid_stop_order(self):

        cases = [
            [
                STOP,
                START,
                (NOP, ""),
            ],
            [
                START,
                (NOP, ""),
                STOP,
                STOP,
            ],
        ]

        for instructions in cases:

            with self.subTest(
                instructions=instructions
            ):

                self.assert_failed(
                    instructions,
                    "STOP marker without active START",
                )

    # ========================================================
    # TEST 10: EMPTY ROI
    # ========================================================

    def test_10_empty_roi(self):

        self.assert_failed(
            [
                START,
                STOP,
            ],
            "Empty trace",
        )


if __name__ == "__main__":

    unittest.main(verbosity=2)
