#!/usr/bin/env bash

set -uo pipefail

cd "$(dirname "$0")"

ROOT="$(realpath ../..)"

PRED=benchmark_results_c2/sodor_c2_predictions.csv

passed=0
failed=0

mkdir -p benchmark_images benchmark_results_c2

while IFS=, read -r name rest; do

    [[ "$name" == "benchmark" ]] && continue

    echo
    echo "========== $name =========="

    ELF="$ROOT/experiments/embench_1m/build_spike/$name/$name.elf"

    HEX="benchmark_images/$name.hex"
    TRACE="benchmark_results_c2/${name}_rtl.csv"
    RESULT="benchmark_results_c2/${name}_result.log"
    DEBUG="benchmark_results_c2/${name}_debug.log"
    CHECK="benchmark_results_c2/${name}_trace_check.log"

    if ! python3 prepare_image.py "$ELF" "$HEX"; then
        echo "$name: IMAGE FAIL"
        failed=$((failed+1))
        continue
    fi

    if ! ./obj_sodor_c2_benchmark/Vtb_sodor_c2_benchmark \
        "+HEX=$HEX" \
        "+TRACE=$TRACE" \
        "+TIMEOUT=20000000" \
        > "$RESULT" 2> "$DEBUG"
    then
        tail -n 20 "$RESULT"
        tail -n 20 "$DEBUG"
        echo "$name: SIMULATION FAIL"
        failed=$((failed+1))
        continue
    fi

    cat "$RESULT"

    if ! grep -q "SODOR_BENCHMARK: PASS" "$RESULT"; then
        echo "$name: FUNCTIONAL FAIL"
        failed=$((failed+1))
        continue
    fi

    if ! python3 compare_trace.py \
        "$ROOT/traces/spike/embench_1m/$name.csv" \
        "$TRACE" > "$CHECK" 2>&1
    then
        cat "$CHECK"
        echo "$name: TRACE FAIL"
        failed=$((failed+1))
        continue
    fi

    cat "$CHECK"

    # Keep only the last 50 debug lines after successful validation.
    tail -n 50 "$DEBUG" > "${DEBUG}.tmp"
    mv "${DEBUG}.tmp" "$DEBUG"

    passed=$((passed+1))

    echo "$name: FUNCTIONAL AND TRACE PASS"

done < "$PRED"

echo
echo "========================================"
echo "FUNCTIONAL + TRACE PASSED: $passed / 17"
echo "FAILED: $failed / 17"

# A functional trace check alone does not establish counter agreement.
if [[ "$passed" -ne 17 || "$failed" -ne 0 ]]; then exit 1; fi
python3 validate_sodor_c2.py
