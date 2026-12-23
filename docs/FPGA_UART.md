# FPGA program loading over UART

[Repository home](../README.md) · [Reproduction guide](REPRODUCE.md)

[tools/uart_load.py](../tools/uart_load.py) consolidates the CoreMark HEX sender and the two Embench binary senders supplied by the author. All five FPGA CPUs use the same `fpga_test_loader` protocol.

## Setup

- FPGA: VC707 with the selected CPU bitstream, UART at 115200 baud, 8 data bits, no parity, one stop bit, no flow control.
- PC: Python 3.10+ and pyserial (`python -m pip install pyserial`). Dry runs and unit tests need only the Python standard library.
- Connect the correct serial port, reset and release the board, and arm the ILA completion trigger (`perf_done`) for measurement.

The wire packet is ASCII `LOAD`, the 32-bit little-endian number of words, then the complete program image as little-endian 32-bit words. Instruction BRAM holds 8192 words (32 KiB). The loader returns no acknowledgement; successful host transmission alone does not prove benchmark completion.

## CoreMark (10 iterations)

From the repository root, check the archived FPGA HEX image first:

```bash
python tools/uart_load.py experiments/coremark/build_fpga/iter_10/coremark_iter10.hex --expected-words 3913 --dry-run
```

Then transmit (replace COM4 with the actual port):

```bash
python tools/uart_load.py experiments/coremark/build_fpga/iter_10/coremark_iter10.hex --expected-words 3913 --port COM4
```

Expected packet: 3913 words, 15652 program bytes, 15660 total packet bytes. Capture ROI counters on ILA after completion. The original script did not require a UART PASS string for CoreMark.

## Embench-IoT

Use a complete original FPGA program binary when available. The repository stores the FPGA ELFs and separate `.text.bin` instruction sections; a `.text.bin` file is **not** a complete program image and must not be used for board loading. To generate a complete image from the original FPGA ELF without recompiling the benchmark:

```bash
riscv64-unknown-elf-objcopy -O binary experiments/embench_1m/build_fpga/aha-mont64/aha-mont64.elf aha-mont64.bin
python tools/uart_load.py aha-mont64.bin --dry-run
python tools/uart_load.py aha-mont64.bin --port COM4 --expect-embench-pass --log results/CPU_A/aha-mont64_uart.txt
```

The `--expect-embench-pass` option collects serial output and returns a nonzero status for a FAIL or missing PASS. By default it waits up to 180 seconds and stops after three seconds of silence following the last received bytes, as in the original Embench scripts. Use `--timeout` or `--idle-timeout` if required. Use a distinct output log for each CPU/workload. The utility does not select a CPU or clock; that is determined by the programmed FPGA bitstream.

For every benchmark except qrduino, the inspected recovered ELF images have whole-word lengths. The qrduino ELF produces a 15715-byte image, so when generating an image from that ELF, explicitly use `--pad-bin` to append one zero byte (3929 words). The default rejects unaligned binary files; the optional padding is reported and included in the wire-payload checksum. This is a documented reconstruction, not a byte-for-byte comparison with the original host-side binary. Prefer the original binary if available.

## Directed and synthetic workloads

The same tool supports the archived word-oriented HEX images (e.g. `experiments/synthetic_branch/SB01.hex`). Specify the selected file and serial port, and use ILA for completion and counters.

## Offline validation

```bash
python -m unittest discover -s tools/tests -p 'test_*.py'
```

Packet formatting, input validation, BRAM limit, optional padding, host-side short-write detection and Embench result classification are tested without a serial connection. The archived CoreMark image and all 17 Embench FPGA ELFs were checked offline (qrduino with explicit padding); the extracted instruction-section Git hashes match the saved `.text.bin` files. The consolidated tool has not yet been used in a fresh physical board run. The original author-supplied source logic was used for protocol compatibility; the CLI, error handling and parameterized paths are packaging changes.
