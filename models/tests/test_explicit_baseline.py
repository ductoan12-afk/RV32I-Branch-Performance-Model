"""Regression checks for selecting the measured RF policy."""
import unittest

from rv32i_decoder import decode
from trace_reader import TraceEntry
from model_m0 import predict_m0
from model_m1 import estimate_stalls_m1, predict_m1
from model_m2 import estimate_stalls_m2, predict_m2


class ExplicitBaselineTests(unittest.TestCase):
    def setUp(self):
        # ADDI x5,x0,1; two intervening NOPs; ADD x6,x5,x0.
        self.trace = [TraceEntry(i, 4 * (i - 1), decode(w)) for i, w in enumerate(
            (0x00100293, 0x00000013, 0x00000013, 0x00028333), 1)]
        self.cycles = 20

    def test_m0_same_baseline(self):
        self.assertEqual(predict_m0(self.trace, self.cycles, "A_RF4", baseline="A_RF4").predicted_cycles, self.cycles)

    def test_m1_rf4_baseline_stall_subtraction(self):
        self.assertEqual(estimate_stalls_m1(self.trace, "A_RF4").total, 1)
        self.assertEqual(estimate_stalls_m1(self.trace, "A").total, 0)
        self.assertEqual(predict_m1(self.trace, self.cycles, "A_RF4", baseline="A_RF4").predicted_cycles, self.cycles)
        self.assertEqual(predict_m1(self.trace, self.cycles, "A", baseline="A_RF4").predicted_cycles, self.cycles - 1)

    def test_m2_rf4_baseline_stall_subtraction(self):
        self.assertEqual(estimate_stalls_m2(self.trace, "A_RF4").total, 1)
        self.assertEqual(estimate_stalls_m2(self.trace, "A").total, 0)
        self.assertEqual(predict_m2(self.trace, self.cycles, "A_RF4", baseline="A_RF4").predicted_cycles, self.cycles)
        self.assertEqual(predict_m2(self.trace, self.cycles, "A", baseline="A_RF4").predicted_cycles, self.cycles - 1)

class InterfaceTests(unittest.TestCase):
    def test_compressed_trace_matches_csv(self):
        import gzip
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from trace_reader import read_trace
        text = "index,pc,instr,taken,marker\n1,0x0,0x00000013,,NONE\n"
        with TemporaryDirectory() as tmp:
            csv_path = Path(tmp) / "trace.csv"
            csv_path.write_text(text, encoding="utf-8")
            gz_path = Path(tmp) / "trace.csv.gz"
            with gzip.open(gz_path, "wt", encoding="utf-8") as stream:
                stream.write(text)
            self.assertEqual(read_trace(csv_path), read_trace(gz_path))

    def test_cli_family_and_legacy_mode(self):
        import subprocess
        import sys
        from pathlib import Path
        root = Path(__file__).resolve().parents[2]
        cmd = [sys.executable, str(root / "models/model_m2.py"),
               str(root / "traces/spike/D1_dual_dependency.csv"), "--baseline-cycles", "5"]
        expected = {
            (): ["A", "C", "C1", "C2", "C3"],
            ("--baseline-config", "A_RF4"): ["A_RF4", "C_RF4", "C1_RF4", "C2_RF4", "C3_RF4"],
            ("--all-configs",): ["A", "C", "C1", "C2", "C3", "A_RF4", "C_RF4", "C3_RF4", "C1_RF4", "C2_RF4"],
        }
        for opts, families in expected.items():
            out = subprocess.check_output(cmd + list(opts), text=True)
            self.assertEqual([line.split()[0] for line in out.splitlines()[1:]], families)
