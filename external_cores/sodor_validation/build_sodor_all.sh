#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "$0")"

V="${VERILATOR:-verilator}"

build_cpu() {
    local rtl="$1"
    local top="$2"
    local out="$3"

    "$V" --binary --timing --assert \
        -j 2 \
        -Wno-fatal \
        --top-module "$top" \
        --Mdir "$out" \
        -I"$rtl" \
        -y "$rtl" \
        +libext+.sv+.v \
        "$rtl/Core.sv" \
        "$top.sv" \
        2>&1 | tee "build_${top}.log"

    test -x "$out/V${top}"
}

build_cpu baseline_sodor_a/rtl \
    tb_sodor_benchmark \
    obj_sodor_benchmark

build_cpu validated_sodor_c/rtl \
    tb_sodor_c_benchmark \
    obj_sodor_c_benchmark

build_cpu validated_sodor_c2/rtl \
    tb_sodor_c2_benchmark \
    obj_sodor_c2_benchmark

echo "ALL THREE BUILDS: PASS"
