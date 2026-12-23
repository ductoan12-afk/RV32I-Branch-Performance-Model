#!/usr/bin/env python3
"""Load an FPGA program image using the shared VC707 UART loader protocol."""

import argparse
import hashlib
import math
from pathlib import Path
import re
import struct
import sys
import time

BRAM_WORDS = 8192
BAUD = 115200


def build_packet(path, expected_words=None, *, pad_bin=False):
    """Return original file bytes, validated word count, and wire packet."""
    if path.name.lower().endswith(".text.bin"):
        raise ValueError("A .text.bin instruction section is not a complete program image")
    raw = path.read_bytes()
    if pad_bin and path.suffix.lower() != ".bin":
        raise ValueError("--pad-bin applies only to a complete .bin image")
    if path.suffix.lower() == ".hex":
        lines = raw.decode("ascii").splitlines()
        if not lines or any(re.fullmatch(r"[0-9a-fA-F]{8}", line) is None
                            for line in lines):
            raise ValueError("HEX requires one eight-digit hexadecimal word per line")
        data = b"".join(int(line, 16).to_bytes(4, "little") for line in lines)
    elif path.suffix.lower() == ".bin":
        data = raw
        if pad_bin and data:
            data += bytes((-len(data)) % 4)
    else:
        raise ValueError("Use a complete .bin program image or a word-oriented .hex file")

    if not data or len(data) % 4:
        raise ValueError("Program must contain a nonzero whole number of 32-bit words")
    words = len(data) // 4
    if words > BRAM_WORDS:
        raise ValueError(f"Program exceeds {BRAM_WORDS} words (32 KiB)")
    if expected_words is not None and words != expected_words:
        raise ValueError(f"Expected {expected_words} words, found {words}")
    return raw, words, b"LOAD" + struct.pack("<I", words) + data


def transmit(ser, packet):
    """Check the host-side transfer; the loader has no ACK."""
    written = ser.write(packet)
    ser.flush()
    if written != len(packet):
        raise IOError(f"Short UART write: {written}/{len(packet)} bytes")


def receive(ser, timeout, idle_timeout):
    output = bytearray()
    start = time.monotonic()
    last_rx = None
    while time.monotonic() - start < timeout:
        chunk = ser.read(ser.in_waiting or 1)
        if chunk:
            output.extend(chunk)
            print(chunk.decode("utf-8", errors="replace"), end="", flush=True)
            last_rx = time.monotonic()
        elif last_rx is not None and time.monotonic() - last_rx >= idle_timeout:
            break
    return bytes(output)


def embench_status(output):
    lines = output.decode("utf-8", errors="replace").splitlines()
    if any("EMBENCH: FAIL" in line for line in lines):
        return "FAIL"
    if any("EMBENCH: PASS" in line for line in lines):
        return "PASS"
    return "UNCONFIRMED"


def positive_seconds(value):
    n = float(value)
    if not math.isfinite(n) or n <= 0:
        raise argparse.ArgumentTypeError("must be a finite positive number")
    return n


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path, help="complete .bin or one 32-bit word/line .hex")
    parser.add_argument("--port", help="serial port, e.g. COM4 or /dev/ttyUSB0")
    parser.add_argument("--expected-words", type=int, help="optional recorded program word count")
    parser.add_argument("--pad-bin", action="store_true",
                        help="explicitly append 0–3 zero bytes to complete the final word")
    parser.add_argument("--dry-run", action="store_true", help="validate packet without pyserial or a board")
    parser.add_argument("--yes", action="store_true", help="skip interactive board-ready confirmation")
    parser.add_argument("--log", type=Path, help="save raw UART output (enables reception)")
    parser.add_argument("--expect-embench-pass", action="store_true",
                        help="receive output and return failure unless EMBENCH: PASS is seen")
    parser.add_argument("--timeout", type=positive_seconds, default=180.0)
    parser.add_argument("--idle-timeout", type=positive_seconds, default=3.0)
    args = parser.parse_args(argv)

    try:
        raw, words, packet = build_packet(args.image, args.expected_words, pad_bin=args.pad_bin)
        print(f"Image: {args.image}\nFile SHA-256: {hashlib.sha256(raw).hexdigest()}")
        if args.pad_bin:
            print(f"Appended zero bytes: {words * 4 - len(raw)}")
        print(f"Program SHA-256: {hashlib.sha256(packet[8:]).hexdigest()}")
        print(f"Words: {words}; program bytes: {words * 4}; packet bytes: {len(packet)}")
        print("Header:", packet[:8].hex(" ").upper())
        print("First word on wire:", packet[8:12].hex(" ").upper())
        if args.dry_run:
            print("PASS: packet validated; no UART connection opened.")
            return 0
        if not args.port:
            parser.error("--port is required unless --dry-run is used")
        if args.log is not None and args.log.exists():
            raise FileExistsError(f"Log already exists: {args.log}; select a new path")
        try:
            import serial
        except ImportError:
            print("Install pyserial: python -m pip install pyserial", file=sys.stderr)
            return 1

        print(f"UART: {args.port}, {BAUD} baud, 8N1, no flow control.")
        print("Use the intended CPU bitstream. Reset and release reset; arm the ILA done trigger.")
        if not args.yes:
            input("Press Enter when the board and ILA are ready (Ctrl-C cancels): ")

        log = None
        if args.log is not None:
            args.log.parent.mkdir(parents=True, exist_ok=True)
            log = args.log.open("xb")
        try:
            with serial.Serial(port=args.port, baudrate=BAUD, bytesize=serial.EIGHTBITS,
                               parity=serial.PARITY_NONE, stopbits=serial.STOPBITS_ONE,
                               timeout=0.2, write_timeout=10, xonxoff=False,
                               rtscts=False, dsrdtr=False) as ser:
                time.sleep(0.2)
                ser.reset_input_buffer()
                transmit(ser, packet)
                print("Host transmission complete. The loader has no ACK.")
                if args.log is not None or args.expect_embench_pass:
                    output = receive(ser, args.timeout, args.idle_timeout)
                    if log is not None:
                        log.write(output)
                        print(f"\nUART log: {args.log}")
                    if args.expect_embench_pass:
                        status = embench_status(output)
                        print(f"\n[EMBENCH] {status}")
                        if status != "PASS":
                            return 1
                print("Check perf_done, the functional result and ROI counters on ILA.")
        finally:
            if log is not None:
                log.close()
        return 0
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    except (KeyboardInterrupt, EOFError):
        print("Cancelled; reset the board before retrying.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
