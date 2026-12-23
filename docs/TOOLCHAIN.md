# Toolchain evidence from archived binaries

The original ELF objects below contain the same `.comment` value, `GCC: () 10.2.0`, and RISC-V attributes `rv32i2p0` and 16-byte stack alignment. Their Git blob hashes were verified against the repository before inspecting them.

| Benchmark | FPGA ELF | Spike ELF |
|---|---|---|
| aha-mont64 | [ELF](../experiments/embench_1m/build_fpga/aha-mont64/aha-mont64.elf) | [ELF](../experiments/embench_1m/build_spike/aha-mont64/aha-mont64.elf) |
| crc32 | [ELF](../experiments/embench_1m/build_fpga/crc32/crc32.elf) | [ELF](../experiments/embench_1m/build_spike/crc32/crc32.elf) |
| CoreMark (10 iterations) | [ELF](../experiments/coremark/build_fpga/iter_10/coremark.elf) | [ELF](../experiments/coremark/build_spike/iter_10/coremark.elf) |

Inspect with GNU binutils (for example, from the repository root):
```bash
readelf -p .comment -A experiments/embench_1m/build_spike/aha-mont64/aha-mont64.elf
```

This recovers the compiler version string from six original artifacts, not the exact toolchain package/build identifier or the complete command line used in the measurement. The Embench build script records the RV32I/ILP32 compilation and linking flags, but the exact original Picolibc version and marker DTB remain unidentified. No substitute binary has been represented as original evidence.
