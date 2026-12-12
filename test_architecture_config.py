import unittest
from dataclasses import replace

from architecture_config import ARCHITECTURES, get_architecture
from rv32i_decoder import decode


class ArchitectureTests(unittest.TestCase):

    def test_five_configurations(self):

        self.assertEqual(
            tuple(ARCHITECTURES),
            ("A", "C", "C1", "C2", "C3", "A_RF4", "C_RF4", "C3_RF4", "C1_RF4", "C2_RF4")
        )

        expected = {
            "A": (),
            "C": ("EX", "MEM", "WB"),
            "C1": ("MEM", "WB"),
            "C2": ("EX", "WB"),
            "C3": ("WB",)
        }

        expected.update({
            name + "_RF4": paths
            for name, paths in list(expected.items())
        })

        for name, paths in expected.items():
            self.assertEqual(
                get_architecture(name).rf_wb_bypass,
                not name.endswith("_RF4")
            )
            self.assertEqual(
                get_architecture(name).id_forwarding,
                paths
            )

    def check_readiness(self, producer, expected):

        for name, pattern in expected.items():

            a = get_architecture(name)

            with self.subTest(cpu=name, producer=producer):

                actual = "".join(
                    str(int(a.operand_ready(
                        producer,
                        age,
                        a.branch_stage
                    )))
                    for age in range(4)
                )

                self.assertEqual(actual, pattern)

    def test_alu_branch_readiness(self):

        self.check_readiness("ALU", {
            "A": "1111",
            "C": "1111",
            "C1": "0111",
            "C2": "1011",
            "C3": "0011"
        })

    def test_load_branch_readiness(self):

        self.check_readiness("LOAD", {
            "A": "0111",
            "C": "0111",
            "C1": "0111",
            "C2": "0011",
            "C3": "0011"
        })

    def test_link_branch_readiness(self):

        self.check_readiness("LINK", {
            "A": "0111",
            "C": "0111",
            "C1": "0111",
            "C2": "0011",
            "C3": "0011"
        })

    def test_common_ex_readiness(self):

        for a in ARCHITECTURES.values():

            for q, pattern in (
                ("ALU", "1111"),
                ("LOAD", "0111"),
                ("LINK", "0111")
            ):

                actual = "".join(
                    str(int(a.operand_ready(q, age, "EX")))
                    for age in range(4)
                )

                expected_pattern = (
                    pattern[:2] + "0" + pattern[3:]
                    if a.name.endswith("_RF4")
                    else pattern
                )
                self.assertEqual(actual, expected_pattern)

    def test_forwarding_bus_contents(self):

        a = get_architecture("C")

        self.assertFalse(a.forwarding_ready("LOAD", "EX", "ID"))
        self.assertFalse(a.forwarding_ready("LINK", "EX", "ID"))

        self.assertTrue(a.forwarding_ready("LOAD", "MEM", "ID"))

        self.assertFalse(a.forwarding_ready("LOAD", "MEM", "EX"))
        self.assertFalse(a.forwarding_ready("LINK", "MEM", "EX"))

        self.assertTrue(a.forwarding_ready("LINK", "WB", "EX"))

    def test_rf_and_guard(self):

        for a in ARCHITECTURES.values():

            for q in ("ALU", "LOAD", "LINK"):

                self.assertTrue(a.operand_ready(q, 3, "EX"))
                self.assertEqual(
                    a.operand_ready(q, 2, "EX"),
                    not a.name.endswith("_RF4")
                )

            self.assertTrue(a.load_use_guard("LOAD", 0))

            self.assertFalse(a.load_use_guard("LOAD", 1))
            self.assertFalse(a.load_use_guard("ALU", 0))

    def test_operand_use_stage(self):

        branch = decode(0x00628463)

        for a in ARCHITECTURES.values():

            self.assertEqual(
                a.operand_use_stage(branch),
                a.branch_stage
            )

            for word in (
                0x002082B3,
                0x00052283,
                0x00552023,
                0x000280E7
            ):

                self.assertEqual(
                    a.operand_use_stage(decode(word)),
                    "EX"
                )

    def test_control_gaps(self):

        for a in ARCHITECTURES.values():

            self.assertEqual(
                a.control_gap(decode(0x00628463), True),
                3 if a.name in ("A", "A_RF4") else 2
            )

            self.assertEqual(
                a.control_gap(decode(0x00628463), False),
                0
            )

            self.assertEqual(
                a.control_gap(decode(0x0000006F)),
                3
            )

            self.assertEqual(
                a.control_gap(decode(0x00000013)),
                0
            )

    def test_scope_and_validation(self):

        a = get_architecture("C")

        self.assertIsNone(a.startup_overhead)

        with self.assertRaises(ValueError):
            a.control_gap(decode(0x0000100F))

        with self.assertRaises(ValueError):
            a.control_gap(decode(0x00628463))

        with self.assertRaises(ValueError):
            a.control_gap(decode(0x00000013), False)

        with self.assertRaises(ValueError):
            a.operand_ready("ALU", -1, "ID")

        with self.assertRaises(ValueError):
            get_architecture("unknown")

        with self.assertRaises(ValueError):
            replace(a, branch_penalty=-1)


if __name__ == "__main__":
    unittest.main()
