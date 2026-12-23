"""Offline tests for the UART packet format, validation and result handling."""
import pathlib
import struct
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from uart_load import BRAM_WORDS, build_packet, embench_status, transmit


class UartLoaderTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = pathlib.Path(self.temp.name)

    def image(self, name, contents):
        path = self.root / name
        path.write_bytes(contents)
        return path

    def test_hex_word_order(self):
        path = self.image("a.hex", b"00010117\r\nDEADBEEF\n")
        _, count, packet = build_packet(path, 2)
        self.assertEqual(count, 2)
        self.assertEqual(packet, b"LOAD\x02\x00\x00\x00\x17\x01\x01\x00\xef\xbe\xad\xde")

    def test_bin_no_byte_swap(self):
        data = b"\x17\x01\x01\x00\xef\xbe\xad\xde"
        _, count, packet = build_packet(self.image("a.bin", data))
        self.assertEqual(count, 2)
        self.assertEqual(packet, b"LOAD" + struct.pack("<I", 2) + data)

    def test_invalid_hex(self):
        for data in (b"", b"00000000\n\n", b"1234567\n", b"ZZZZZZZZ\n", b"0x00000001\n"):
            with self.subTest(data=data), self.assertRaises(ValueError):
                build_packet(self.image("a.hex", data))

    def test_empty_or_unaligned_bin(self):
        for data in (b"", b"123"):
            with self.subTest(data=data), self.assertRaises(ValueError):
                build_packet(self.image("a.bin", data))

    def test_explicit_zero_padding(self):
        _, count, packet = build_packet(self.image("a.bin", b"123"), pad_bin=True)
        self.assertEqual(count, 1)
        self.assertEqual(packet[8:], b"123\x00")
        with self.assertRaises(ValueError):
            build_packet(self.image("empty.bin", b""), pad_bin=True)
        with self.assertRaises(ValueError):
            build_packet(self.image("a.hex", b"00000000"), pad_bin=True)

    def test_bram_limit(self):
        _, count, _ = build_packet(self.image("max.bin", bytes(BRAM_WORDS * 4)))
        self.assertEqual(count, BRAM_WORDS)
        with self.assertRaises(ValueError):
            build_packet(self.image("big.bin", bytes((BRAM_WORDS + 1) * 4)))

    def test_expected_count(self):
        with self.assertRaises(ValueError):
            build_packet(self.image("a.bin", bytes(4)), 2)

    def test_extension(self):
        for name in ("a.elf", "a.text.bin"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                build_packet(self.image(name, bytes(4)))

    def test_short_write(self):
        class SerialStub:
            def write(self, packet):
                return len(packet) - 1
            def flush(self):
                pass
        with self.assertRaises(IOError):
            transmit(SerialStub(), bytes(8))

    def test_full_write(self):
        class SerialStub:
            def write(self, packet):
                return len(packet)
            def flush(self):
                pass
        transmit(SerialStub(), bytes(8))

    def test_status(self):
        self.assertEqual(embench_status(b"EMBENCH: PASS\r\n"), "PASS")
        self.assertEqual(embench_status(b"EMBENCH: FAIL\n"), "FAIL")
        self.assertEqual(embench_status(b"EMBENCH: PASS\nEMBENCH: FAIL\n"), "FAIL")
        self.assertEqual(embench_status(b""), "UNCONFIRMED")


if __name__ == "__main__":
    unittest.main()
