#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
EXP="$ROOT/experiments/embench_1m"
TRACE="$ROOT/traces/spike/embench_1m"

cd "$ROOT"

grep -qx 'TOTAL: 17/17 PASS' \
    "$EXP/results/cpu_a_spike_check.txt"

mkdir -p "$EXP/results/predictions"

while IFS=, read -r name retired cycles branches taken stall branch_stall
do
    echo
    echo "========================================"
    echo "BENCHMARK: $name"
    echo "BASELINE CYCLES: $cycles"
    echo "========================================"

    trace="$TRACE/$name.csv"
    [[ -f "$trace" ]] || trace="$trace.gz"
    [[ -f "$trace" ]] || { echo "Missing trace: $name" >&2; exit 1; }

    for model in m0 m1 m2; do

        echo "RUNNING ${model^^}: $name"

        /usr/bin/time -v python3 "models/model_${model}.py" \
            "$trace" \
            --baseline-cycles "$cycles" \
            2>&1 | tee "$EXP/results/predictions/${name}_${model^^}.txt"

        echo "$name ${model^^}: PASS"

    done

done < <(tail -n +2 "$EXP/results/cpu_a_measured.csv")

echo
echo "ALL 51 MODEL RUNS: PASS"
