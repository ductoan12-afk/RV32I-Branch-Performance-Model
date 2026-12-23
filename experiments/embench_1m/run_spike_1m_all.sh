#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
SPIKE="${SPIKE:-$HOME/riscv-isa-sim/build/spike}"
DTB="${SPIKE_DTB:-$ROOT/experiments/marker_smoke/spike_marker.dtb}"

if [[ ! -x "$SPIKE" ]] && ! command -v "$SPIKE" > /dev/null 2>&1; then
    echo "Spike executable not found; set SPIKE to its executable path." >&2
    exit 1
fi
if [[ ! -f "$DTB" ]]; then
    echo "Marker DTB not found. Restore experiments/marker_smoke/spike_marker.dtb or set SPIKE_DTB." >&2
    exit 1
fi
# Resolve relative overrides before changing working directory.
DTB="$(realpath "$DTB")"
if [[ "$SPIKE" == */* ]]; then SPIKE="$(realpath "$SPIKE")"; fi
TRACE_DIR="$ROOT/traces/spike/embench_1m"

cd "$ROOT/experiments/embench_1m"

mkdir -p "$TRACE_DIR" results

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

for name in "${BENCHMARKS[@]}"; do

    echo
    echo "========================================"
    echo "SPIKE: $name"
    echo "========================================"

    if [[ "$name" == "wikisort" ]]; then
        limit=8000000
    else
        limit=5000000
    fi

    elf="build_spike/$name/$name.elf"
    raw="build_spike/$name/${name}_raw.log"
    csv="$TRACE_DIR/$name.csv"

    START_PC=$(riscv64-unknown-elf-nm -n "$elf" |
        awk '$3=="_start"{print "0x"$1}')

    STOP_PC=$(riscv64-unknown-elf-nm -n "$elf" |
        awk '$3=="finished"{print "0x"$1}')

    [[ -n "$START_PC" && -n "$STOP_PC" ]]

    echo "Instruction limit: $limit"

    "$SPIKE" \
        --isa=RV32I \
        --dtb="$DTB" \
        -m0x10000000:0x1000,0x80000000:0x04000000 \
        --log-commits \
        --instructions="$limit" \
        --log="$raw" \
        "$elf"

    last_pc=$(tail -n 1 "$raw" | awk '{print $4}')

    if [[ "$last_pc" != "$STOP_PC" ]]; then
        echo "[ERROR] Benchmark not finished: $name"
        exit 1
    fi

    echo "FINISHED PC: PASS"

    grep -nE 'mem 0x100000(14|00) ' "$raw" |
        tee "results/${name}_markers.txt"

    roi=$(awk -F: '
        /mem 0x10000014 0x00000001$/ {
            start=$1
            ns++
        }

        /mem 0x10000014 0x00000002$/ {
            stop=$1
            nt++
        }

        /mem 0x10000000 / {
            led=$1
            pass=($0 ~ /0x000000a5$/)
        }

        END {
            if (ns != 1 || nt != 1 ||
                stop <= start || !pass || led <= stop)
                exit 1

            print stop-start-1
        }
    ' "results/${name}_markers.txt")

    echo "FUNCTIONAL VERIFICATION: PASS"
    echo "ROI retired: $roi"

    python3 "$ROOT/models/spike_trace_extractor.py" \
        "$raw" "$csv" \
        --start-pc "$START_PC" \
        --stop-pc "$STOP_PC" \
        --markers \
        2>&1 | tee "results/${name}_trace.txt"

    grep -q 'TRACE EXTRACTION: PASS' \
        "results/${name}_trace.txt"

    extracted=$(awk '$1=="Retired"{print $3}' \
        "results/${name}_trace.txt")

    if [[ "$extracted" != "$roi" ]]; then
        echo "[ERROR] ROI retired mismatch: $name"
        exit 1
    fi

    echo "ROI COUNTER CHECK: PASS"
    echo "BENCHMARK $name: PASS"

done

echo
echo "ALL 17 SPIKE BENCHMARKS: PASS"
