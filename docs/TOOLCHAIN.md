# Benchmark toolchain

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

The author also checked the original Linux environment: `riscv64-unknown-elf-gcc --version` reports `riscv64-unknown-elf-gcc () 10.2.0`, consistent with these ELF files.

## Picolibc (Embench)

The author recovered the original Debian package from `~/embench_rv32i/` and checked its package metadata and SHA-256:

| Field | Value |
|---|---|
| Package | `picolibc-riscv64-unknown-elf` |
| Version | `1.7.4-1` |
| Filename | `picolibc-riscv64-unknown-elf_1.7.4-1_all.deb` |
| SHA-256 | `a71a928396e8b8d52e4b5ed50369beb6ff230ab84632efd7e6cf87ddcb1babc9` |

With the matching package and GCC 10.2.0 installed, run the following from the repository root in a Linux working copy. Set `PKG` to the downloaded package path:

```bash
PKG=/path/to/picolibc-riscv64-unknown-elf_1.7.4-1_all.deb
printf '%s  %s\n' a71a928396e8b8d52e4b5ed50369beb6ff230ab84632efd7e6cf87ddcb1babc9 "$PKG" | sha256sum -c - &&
    dpkg-deb -x "$PKG" "$HOME/embench_rv32i/picolibc_local"
```

The build script expects the extracted root at `$HOME/embench_rv32i/picolibc_local/usr/lib/picolibc/riscv64-unknown-elf`, or an equivalent path supplied via `PICOLIBC_ROOT`. It links `lib/rv32i/ilp32/libc.a` and `libm.a`. See the [reproduction guide](REPRODUCE.md) and [build script](../experiments/embench_1m/build_embench.sh).

The author inspected the recovered package and compiler metadata. The exact compiler distribution/build hash and historical installed-library byte-for-byte comparison have not been established; a fresh benchmark rebuild has not been performed. The checked-in ELF files remain the original replay inputs.
