#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

passed=0
failed=0

BENCHMARKS=(
    aha-mont64
    crc32
    edn
    huffbench
    matmult-int
    minver
    nettle-aes
    nettle-sha256
    nsichneu
    picojpeg
    qrduino
    sglib-combined
    slre
    st
    statemate
    ud
    wikisort
)

mkdir -p results

for name in "${BENCHMARKS[@]}"; do

    echo
    echo "========================================"
    echo "BUILD: $name"
    echo "========================================"

    if ./build_embench.sh "$name" \
        > "results/${name}_build.log" 2>&1
    then
        echo "BUILD $name: PASS"
    else
        echo "BUILD $name: FAIL"
        failed=$((failed+1))
        continue
    fi

    fpga="build_fpga/$name"
    spike="build_spike/$name"

    if cmp -s "$fpga/$name.text.bin" \
              "$spike/$name.text.bin"
    then
        echo "$name: TEXT IDENTICAL"
    else
        echo "$name: TEXT NEED INSPECTION"
        failed=$((failed+1))
        continue
    fi

    if cmp -s "$fpga/$name.bin" \
              "$spike/$name.bin"
    then
        echo "$name: BIN IDENTICAL"
    else
        echo "$name: BIN NEED INSPECTION"
    fi

    bytes=$(wc -c < "$fpga/$name.bin")

    echo "Binary bytes: $bytes"

    if (( bytes > 0 && bytes <= 32768 )); then
        echo "BRAM SIZE: PASS"
        passed=$((passed+1))
    else
        echo "BRAM SIZE: FAIL"
        failed=$((failed+1))
    fi

done

echo
echo "BUILD BATCH: $passed/17 PASS; $failed FAIL"
[[ "$passed" -eq 17 && "$failed" -eq 0 ]]
