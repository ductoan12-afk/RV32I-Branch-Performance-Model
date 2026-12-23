#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

ITERATIONS="${1:-10}"  # ten-iteration ROI used in the manuscript

CC=riscv64-unknown-elf-gcc
OBJCOPY=riscv64-unknown-elf-objcopy
OBJDUMP=riscv64-unknown-elf-objdump
SIZE=riscv64-unknown-elf-size

CFLAGS=(
    -march=rv32i
    -mabi=ilp32
    -O2
    -ffreestanding
    -fno-builtin
    -msmall-data-limit=0
    -mcmodel=medany
    -Isrc
    -DSTANDALONE=1
    -DPERFORMANCE_RUN=1
    -DTOTAL_DATA_SIZE=2000
    -DITERATIONS="$ITERATIONS"
    -DCOREMARK_CPU_CLOCK_HZ=149000000
    '-DCOMPILER_FLAGS="RV32I GCC -O2"'
)

SOURCES=(
    src/startup.S
    src/core_main.c
    src/core_list_join.c
    src/core_matrix.c
    src/core_state.c
    src/core_util.c
    src/core_portme.c
    src/ee_printf.c
)

for target in fpga spike; do

    OUT="build_${target}/iter_${ITERATIONS}"
    mkdir -p "$OUT"

    echo "========================================"
    echo "Building CoreMark: $target"
    echo "Iterations: $ITERATIONS"
    echo "========================================"

    "$CC" "${CFLAGS[@]}" \
        -nostdlib \
        -nostartfiles \
        -static \
        -Wl,--no-relax \
        -Wl,--build-id=none \
        -Wl,-Map,"$OUT/coremark.map" \
        -T "src/linker_${target}.ld" \
        "${SOURCES[@]}" \
        -lgcc \
        -o "$OUT/coremark.elf"

    "$OBJCOPY" -O binary \
        "$OUT/coremark.elf" \
        "$OUT/coremark.bin"

    "$OBJDUMP" -d \
        "$OUT/coremark.elf" \
        > "$OUT/coremark.dump"

    "$OBJCOPY" -O binary --only-section=.text \
        "$OUT/coremark.elf" \
        "$OUT/coremark.text.bin"

    "$SIZE" "$OUT/coremark.elf"

done

echo "CoreMark build: PASS"
