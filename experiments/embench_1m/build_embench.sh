#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

NAME="${1:?Usage: ./build_embench.sh benchmark_name}"

CC=riscv64-unknown-elf-gcc
OBJCOPY=riscv64-unknown-elf-objcopy
OBJDUMP=riscv64-unknown-elf-objdump
SIZE=riscv64-unknown-elf-size

PIC="${PICOLIBC_ROOT:-$HOME/embench_rv32i/picolibc_local/usr/lib/picolibc/riscv64-unknown-elf}"
LIBDIR="$PIC/lib/rv32i/ilp32"

if [[ ! -d "$PIC/include" || ! -f "$LIBDIR/libc.a" || ! -f "$LIBDIR/libm.a" ]]; then
    echo "Missing Picolibc headers or RV32I/ILP32 libraries. Set PICOLIBC_ROOT to the correct installation." >&2
    exit 1
fi

FLAGS=(
    -march=rv32i
    -mabi=ilp32
    -O2
    -ffreestanding
    -fno-builtin
    -ffunction-sections
    -fdata-sections
    -Werror=implicit-function-declaration
    -msmall-data-limit=0
    -mcmodel=medany
    -mno-relax
    -DCPU_MHZ=1
    -DWARMUP_HEAT=1
    -isystem "$PIC/include"
    -include string.h
    -Isupport
)

[[ -d "src/$NAME" ]] || {
    echo "Benchmark not found: $NAME"
    exit 1
}

shopt -s nullglob
BENCH_SOURCES=(src/"$NAME"/*.c)

[[ ${#BENCH_SOURCES[@]} -gt 0 ]] || {
    echo "No benchmark source files"
    exit 1
}

OBJDIR="build_common/$NAME"
mkdir -p "$OBJDIR"

SOURCES=(
    port/main_checked.c
    support/beebsc.c
    port/port.c
    "${BENCH_SOURCES[@]}"
)

OBJS=()

for src in "${SOURCES[@]}"; do

    obj="$OBJDIR/${src//\//_}.o"

    "$CC" "${FLAGS[@]}" \
        -c "$src" -o "$obj"

    OBJS+=("$obj")

done

for target in fpga spike; do

    OUT="build_${target}/$NAME"
    mkdir -p "$OUT"

    echo "========================================"
    echo "Benchmark: $NAME"
    echo "Target   : $target"
    echo "========================================"

    "$CC" \
        -march=rv32i \
        -mabi=ilp32 \
        -mcmodel=medany \
        -mno-relax \
        -msmall-data-limit=0 \
        -nostdlib \
        -nostartfiles \
        -static \
        -Wl,--no-relax \
        -Wl,--gc-sections \
        -Wl,--build-id=none \
        -Wl,-Map,"$OUT/$NAME.map" \
        -T "port/linker_${target}.ld" \
        port/startup.S \
        "${OBJS[@]}" \
        -Wl,--start-group \
        "$LIBDIR/libm.a" \
        "$LIBDIR/libc.a" \
        -lgcc \
        -Wl,--end-group \
        -o "$OUT/$NAME.elf"

    "$OBJCOPY" -O binary \
        "$OUT/$NAME.elf" \
        "$OUT/$NAME.bin"

    "$OBJCOPY" -O binary --only-section=.text \
        "$OUT/$NAME.elf" \
        "$OUT/$NAME.text.bin"

    "$OBJDUMP" -d \
        "$OUT/$NAME.elf" \
        > "$OUT/$NAME.dump"

    "$SIZE" "$OUT/$NAME.elf"

    echo "Binary bytes: $(wc -c < "$OUT/$NAME.bin")"

done

echo "========================================"

if cmp -s \
    "build_fpga/$NAME/$NAME.text.bin" \
    "build_spike/$NAME/$NAME.text.bin"
then
    echo "TEXT IDENTICAL: PASS"
else
    echo "TEXT DIFFERENT: NEED INSPECTION" >&2
    exit 1
fi

echo "BUILD COMPLETE: $NAME"
