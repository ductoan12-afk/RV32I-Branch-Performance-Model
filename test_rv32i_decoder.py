"""Independent encoding examples and operand-use regression tests."""
import unittest
from rv32i_decoder import decode, DecodeError


class DecoderTests(unittest.TestCase):
    def test_r_type(self):
        for word, name in [(0x002082B3, 'ADD'), (0x40418333, 'SUB'),
                           (0x002092B3, 'SLL'), (0x0020A2B3, 'SLT'),
                           (0x0020B2B3, 'SLTU'), (0x0020C2B3, 'XOR'),
                           (0x0020D2B3, 'SRL'), (0x4020D2B3, 'SRA'),
                           (0x0020E2B3, 'OR'), (0x0020F2B3, 'AND')]:
            with self.subTest(name=name):
                d = decode(word)
                self.assertEqual(d.mnemonic, name)
                self.assertEqual(d.source_registers, (3, 4) if name == 'SUB' else (1, 2))
                self.assertEqual(d.rd, 6 if name == 'SUB' else 5)
                self.assertEqual(d.producer_type, 'ALU')
                self.assertTrue(d.writes_register)

    def test_i_type(self):
        for word, name, imm in [(0x00500313, 'ADDI', 5), (0xFFF0A293, 'SLTI', -1),
                                (0xFFF0B293, 'SLTIU', -1), (0xFFF0C293, 'XORI', -1),
                                (0xFFF0E293, 'ORI', -1), (0xFFF0F293, 'ANDI', -1),
                                (0x01F09293, 'SLLI', 31), (0x01F0D293, 'SRLI', 31),
                                (0x41F0D293, 'SRAI', 31)]:
            with self.subTest(name=name):
                d = decode(word)
                self.assertEqual((d.mnemonic, d.immediate), (name, imm))
                self.assertTrue(d.uses_rs1)
                self.assertFalse(d.uses_rs2)
                self.assertEqual(d.producer_type, 'ALU')
                self.assertTrue(d.writes_register)

    def test_load(self):
        for word, name in [(0xFFC50283, 'LB'), (0xFFC51283, 'LH'),
                           (0xFFC52283, 'LW'), (0xFFC54283, 'LBU'), (0xFFC55283, 'LHU')]:
            with self.subTest(name=name):
                d = decode(word)
                self.assertEqual((d.mnemonic, d.rs1, d.rs2, d.rd, d.immediate), (name, 10, None, 5, -4))
                self.assertEqual(d.producer_type, 'LOAD')
                self.assertTrue(d.writes_register)

    def test_store(self):
        for word, name in [(0xFE550E23, 'SB'), (0xFE551E23, 'SH'), (0xFE552E23, 'SW')]:
            with self.subTest(name=name):
                d = decode(word)
                self.assertEqual((d.mnemonic, d.rs1, d.rs2, d.rd, d.immediate), (name, 10, 5, None, -4))
                self.assertFalse(d.writes_register)
                self.assertEqual(d.producer_type, 'NONE')

    def test_branches(self):
        for word, name in [(0x00628463, 'BEQ'), (0x00629463, 'BNE'),
                           (0x0062C463, 'BLT'), (0x0062D463, 'BGE'),
                           (0x0062E463, 'BLTU'), (0x0062F463, 'BGEU')]:
            with self.subTest(name=name):
                d = decode(word)
                self.assertEqual((d.mnemonic, d.rs1, d.rs2, d.rd, d.immediate), (name, 5, 6, None, 8))
                self.assertTrue(d.is_branch)
                self.assertFalse(d.is_jump or d.writes_register)
        self.assertEqual(decode(0xFE000EE3).immediate, -4)
        self.assertEqual(decode(0x80000063).immediate, -4096)
        self.assertEqual(decode(0x7E000FE3).immediate, 4094)

    def test_upper_immediates(self):
        for word, name in [(0x00028337, 'LUI'), (0x00028317, 'AUIPC')]:
            d = decode(word)
            self.assertEqual((d.mnemonic, d.source_registers, d.rd, d.immediate), (name, (), 6, 0x28000))
            self.assertTrue(d.writes_register)
        self.assertEqual(decode(0xFFFFF2B7).immediate, -4096)

    def test_jumps(self):
        for word, name, rs1, rd, imm in [(0x008000EF, 'JAL', None, 1, 8),
                                        (0xFFDFF0EF, 'JAL', None, 1, -4),
                                        (0x800000EF, 'JAL', None, 1, -1048576),
                                        (0x7FFFF0EF, 'JAL', None, 1, 1048574),
                                        (0xFFC280E7, 'JALR', 5, 1, -4)]:
            with self.subTest(word=hex(word)):
                d = decode(word)
                self.assertEqual((d.mnemonic, d.rs1, d.rs2, d.rd, d.immediate), (name, rs1, None, rd, imm))
                self.assertTrue(d.is_jump and d.writes_register)
                self.assertFalse(d.is_branch)
                self.assertEqual(d.producer_type, 'LINK')

    def test_fence_flags(self):
        for word, name in [(0x0FF0000F, 'FENCE'), (0x0000100F, 'FENCE.I')]:
            d = decode(word)
            self.assertEqual(d.mnemonic, name)
            self.assertEqual(d.source_registers, ())
            self.assertFalse(d.writes_register)
            self.assertTrue(d.requires_special_timing)

    def test_x0(self):
        for word in [0x00000013, 0x00208033, 0x00052003, 0x0080006F]:
            d = decode(word)
            self.assertEqual(d.rd, 0)
            self.assertFalse(d.writes_register)
        self.assertEqual(decode(0x00000013).source_registers, (0,))
        self.assertEqual(decode(0x00000013).dependency_registers, ())
        self.assertEqual(decode(0x00528463).dependency_registers, (5, 5))

    def test_false_dependencies(self):
        load = decode(0x00052283)  # LW x5,0(x10)
        self.assertEqual(load.rd, 5)
        for word in [0x00500313, 0x0055A303, 0x00028337]:
            self.assertNotIn(load.rd, decode(word).dependency_registers)
        for word in [0x00728333, 0x00538333, 0x00128313, 0x00028463, 0x00500463, 0x00552023]:
            self.assertIn(load.rd, decode(word).dependency_registers)

    def test_unsupported_encodings(self):
        for word in [0, 0x022082B3, 0x02009293, 0x00053283, 0x00553023,
                     0x0062A463, 0x000010E7, 0x0000200F, 0x00000073,
                     0x00100073, 0xC0002573, -1, 1 << 32, True, '00000013']:
            with self.subTest(word=word):
                with self.assertRaises(DecodeError):
                    decode(word)


if __name__ == '__main__':
    unittest.main(verbosity=2)
