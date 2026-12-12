
import csv
import io
import tempfile
import unittest

from contextlib import redirect_stdout
from pathlib import Path

from spike_trace_extractor import (
    branch_immediate,
    evaluate_branch,
    resolve_branch,
    update_registers,
    extract_trace,
)


MASK32 = 0xFFFFFFFF
START = 0x80000000
STOP = 0x80000010


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def enc_branch(funct3, rs1, rs2, imm):

    imm &= 0x1FFF

    return (
        (((imm >> 12) & 1) << 31)
        | (((imm >> 5) & 0x3F) << 25)
        | (rs2 << 20)
        | (rs1 << 15)
        | (funct3 << 12)
        | (((imm >> 1) & 0xF) << 8)
        | (((imm >> 11) & 1) << 7)
        | 0x63
    )


def commit(pc, instr, tail=""):

    return (
        f"core   0: 3 "
        f"0x{pc:08x} "
        f"(0x{instr:08x})"
        f"{tail}\n"
    )


# ============================================================
# UNIT TESTS
# ============================================================

class TestSpikeTraceExtractor(unittest.TestCase):

    def setUp(self):

        self.tempdir = tempfile.TemporaryDirectory()

        self.root = Path(self.tempdir.name)

        self.raw = self.root / "raw.log"
        self.output = self.root / "trace.csv"

    def tearDown(self):

        self.tempdir.cleanup()

    def run_extractor(self, lines, start=START, stop=STOP):

        self.raw.write_text(
            "".join(lines),
            encoding="utf-8",
        )

        with redirect_stdout(io.StringIO()):

            extract_trace(
                self.raw,
                self.output,
                start,
                stop,
            )

        with self.output.open(
            newline="",
            encoding="utf-8",
        ) as f:

            return list(csv.DictReader(f))

    # ========================================================
    # TEST 01: ALL SIX BRANCH TYPES
    # ========================================================

    def test_01_all_branch_types(self):

        cases = [
            # funct3, rs1 value, rs2 value, expected
            (0, 5, 5, 1),           # BEQ T
            (0, 5, 6, 0),           # BEQ NT

            (1, 5, 6, 1),           # BNE T
            (1, 5, 5, 0),           # BNE NT

            (4, MASK32, 1, 1),      # BLT T
            (4, 1, MASK32, 0),      # BLT NT

            (5, 1, MASK32, 1),      # BGE T
            (5, MASK32, 1, 0),      # BGE NT

            (6, 1, MASK32, 1),      # BLTU T
            (6, MASK32, 1, 0),      # BLTU NT

            (7, MASK32, 1, 1),      # BGEU T
            (7, 1, MASK32, 0),      # BGEU NT
        ]

        for funct3, a, b, expected in cases:

            with self.subTest(
                funct3=funct3,
                a=a,
                b=b,
            ):

                registers = [None] * 32

                registers[0] = 0
                registers[5] = a
                registers[6] = b

                instr = enc_branch( funct3, 5, 6, 8)

                self.assertEqual(
                    evaluate_branch(instr, registers),
                    expected,
                )

    # ========================================================
    # TEST 02: BRANCH IMMEDIATE
    # ========================================================

    def test_02_branch_immediate(self):

        for imm in (
            -4096, -16, -4, 0, 4, 8, 16, 4094
        ):

            with self.subTest(imm=imm):

                instr = enc_branch(0, 5, 6, imm)

                self.assertEqual(
                    branch_immediate(instr),
                    imm,
                )

    # ========================================================
    # TEST 03: OUTCOME FROM NEXT PC
    # ========================================================

    def test_03_branch_next_pc(self):

        instr = enc_branch(0, 5, 6, 8)

        self.assertEqual(
            resolve_branch(
                START, instr, START + 8, None
            ),
            1,
        )

        self.assertEqual(
            resolve_branch(
                START, instr, START + 4, None
            ),
            0,
        )

        backward = enc_branch(0, 5, 6, -8)

        self.assertEqual(
            resolve_branch(
                START, backward, START - 8, None
            ),
            1,
        )

    # ========================================================
    # TEST 04: AMBIGUOUS PC+4 BRANCH
    # ========================================================

    def test_04_ambiguous_branch(self):

        instr = enc_branch(0, 5, 6, 4)

        self.assertEqual(
            resolve_branch(
                START, instr, START + 4, 1
            ),
            1,
        )

        self.assertEqual(
            resolve_branch(
                START, instr, START + 4, 0
            ),
            0,
        )

        with self.assertRaises(ValueError):

            resolve_branch(
                START, instr, START + 4, None
            )

    # ========================================================
    # TEST 05: INVALID PC TRANSITION
    # ========================================================

    def test_05_invalid_transition(self):

        instr = enc_branch(0, 5, 6, 8)

        with self.assertRaises(ValueError):

            resolve_branch(
                START, instr, START + 12, None
            )

    # ========================================================
    # TEST 06: PC AND REGISTER OUTCOME MISMATCH
    # ========================================================

    def test_06_outcome_mismatch(self):

        instr = enc_branch(0, 5, 6, 8)

        with self.assertRaises(ValueError):

            resolve_branch(
                START, instr, START + 8, 0
            )

    # ========================================================
    # TEST 07: REGISTER TRACKING
    # ========================================================

    def test_07_register_tracking(self):

        registers = [None] * 32
        registers[0] = 0

        update_registers(
            registers,
            " x5 0x0000000c mem 0x80000040",
        )

        self.assertEqual(registers[5], 12)
        self.assertIsNone(registers[6])

        update_registers(
            registers,
            " x5 0xffffffff x0 0x12345678",
        )

        self.assertEqual(registers[5], MASK32)
        self.assertEqual(registers[0], 0)

    # ========================================================
    # TEST 08: COMPLETE TRACE WITH BOOT
    # ========================================================

    def test_08_complete_trace(self):

        beq = enc_branch(0, 5, 6, 8)
        bne = enc_branch(1, 5, 6, 8)

        lines = [

            # Boot instructions: excluded.
            commit(
                0x1000,
                0x00500313,
                " x6 0x00000005",
            ),

            # ADDI x5, x0, 5
            commit(
                START,
                0x00500293,
                " x5 0x00000005",
            ),

            # BEQ: taken
            commit(START + 4, beq),

            # START+8 skipped.

            # BNE: not taken
            commit(START + 12, bne),

            # STOP
            commit(STOP, 0x0000006F),

            # Repeated terminal loop.
            commit(STOP, 0x0000006F),
        ]

        rows = self.run_extractor(lines)

        self.assertEqual(len(rows), 3)

        self.assertEqual(
            [r["index"] for r in rows],
            ["1", "2", "3"],
        )

        self.assertEqual(
            [r["pc"] for r in rows],
            [
                "0x80000000",
                "0x80000004",
                "0x8000000C",
            ],
        )

        self.assertEqual(
            [r["taken"] for r in rows],
            ["", "1", "0"],
        )

        self.assertTrue(
            all(r["marker"] == "NONE" for r in rows)
        )

    # ========================================================
    # TEST 09: BRANCH IMMEDIATELY BEFORE STOP
    # ========================================================

    def test_09_branch_before_stop(self):

        instr = enc_branch(0, 0, 0, 16)

        lines = [
            commit(START, instr),
            commit(STOP, 0x0000006F),
        ]

        rows = self.run_extractor(lines)

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["taken"], "1")

    # ========================================================
    # TEST 10: MISSING START
    # ========================================================

    def test_10_missing_start(self):

        lines = [
            commit(0x1000, 0x00000013),
            commit(STOP, 0x0000006F),
        ]

        with self.assertRaisesRegex(
            ValueError, "START PC"
        ):

            self.run_extractor(lines)

        self.assertFalse(self.output.exists())

    # ========================================================
    # TEST 11: MISSING STOP
    # ========================================================

    def test_11_missing_stop(self):

        lines = [
            commit(START, 0x00000013),
            commit(START + 4, 0x00000013),
        ]

        with self.assertRaisesRegex(
            ValueError, "STOP PC"
        ):

            self.run_extractor(lines)

        self.assertFalse(self.output.exists())

        self.assertFalse(
            self.root.joinpath("trace.csv.tmp").exists()
        )

    # ========================================================
    # TEST 12: MALFORMED RAW LOG
    # ========================================================

    def test_12_malformed_log(self):

        lines = [
            commit(START, 0x00000013),
            "INVALID COMMIT LOG\n",
            commit(STOP, 0x0000006F),
        ]

        with self.assertRaisesRegex(
            ValueError, "Unexpected log line"
        ):

            self.run_extractor(lines)

    # ========================================================
    # TEST 13: PC+4 BRANCH EXTRACTION
    # ========================================================

    def test_13_offset_four_extraction(self):

        beq = enc_branch(0, 5, 0, 4)
        bne = enc_branch(1, 5, 0, 4)

        lines = [

            # ADDI x5, x0, 1
            commit(
                START,
                0x00100293,
                " x5 0x00000001",
            ),

            # BNE x5, x0, +4: taken.
            commit(START + 4, bne),

            # BEQ x5, x0, +4: not taken.
            commit(START + 8, beq),

            commit(START + 12, 0x00000013),

            commit(STOP, 0x0000006F),
        ]

        rows = self.run_extractor(lines)

        self.assertEqual(len(rows), 4)

        self.assertEqual(
            [r["taken"] for r in rows],
            ["", "1", "0", ""],
        )


if __name__ == "__main__":

    unittest.main(verbosity=2)
