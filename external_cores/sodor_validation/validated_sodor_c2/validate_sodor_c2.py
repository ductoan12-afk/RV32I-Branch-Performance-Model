import csv
import re
from pathlib import Path

root = Path("benchmark_results_c2")

fields = {
    "retired": "Retired",
    "branches": "Branches",
    "taken": "Taken",
    "total_stall": "Total stall",
    "branch_stall": "Branch stall",
    "stop_stall": "STOP stall",
    "cycles": "Cycles"
}

passed = 0
failed = 0

summary = []

print(
    f"{'Benchmark':18s} "
    f"{'Pred.Cycles':>12s} "
    f"{'RTL Cycles':>12s} "
    f"{'Delta C':>9s} "
    f"{'Delta S':>9s} "
    f"{'Delta BS':>9s} "
    f"Result"
)

print("-" * 90)

with (root / "sodor_c2_predictions.csv").open() as f:

    for p in csv.DictReader(f):

        name = p["benchmark"]

        result_file = root / f"{name}_result.log"
        check_file = root / f"{name}_trace_check.log"

        if not result_file.exists() or not check_file.exists():
            print(f"{name:18s} MISSING RESULT")
            failed += 1
            continue

        log = result_file.read_text()
        check = check_file.read_text()

        measured = {}

        for key, label in fields.items():

            m = re.search(
                rf"^{re.escape(label)}\s*=\s*(\d+)",
                log,
                re.M
            )

            if m:
                measured[key] = int(m.group(1))

        if len(measured) != len(fields):
            print(f"{name:18s} INCOMPLETE COUNTERS")
            failed += 1
            continue

        delta = {
            key: measured[key] - int(p[key])
            for key in fields
        }

        ok = (
            all(v == 0 for v in delta.values())
            and "SODOR_BENCHMARK: PASS" in log
            and "REPORT SIGNATURE: PASS" in log
            and "TRACE COMPARISON: PASS" in check
            and bool(re.search(
                r"^Full stall\s*=\s*0\s*$",
                log, re.M
            ))
        )

        status = "PASS" if ok else "FAIL"

        passed += int(ok)
        failed += int(not ok)

        print(
            f"{name:18s} "
            f"{int(p['cycles']):12d} "
            f"{measured['cycles']:12d} "
            f"{delta['cycles']:9d} "
            f"{delta['total_stall']:9d} "
            f"{delta['branch_stall']:9d} "
            f"{status}"
        )

        row = {
            "benchmark": name
        }

        for key in fields:
            row[f"pred_{key}"] = int(p[key])
            row[f"rtl_{key}"] = measured[key]
            row[f"delta_{key}"] = delta[key]

        row["status"] = status

        summary.append(row)

if summary:

    with (root / "sodor_c2_validation.csv").open(
        "w", newline=""
    ) as f:

        writer = csv.DictWriter(
            f, fieldnames=list(summary[0])
        )

        writer.writeheader()
        writer.writerows(summary)

print("=" * 90)
print(f"SODOR_C2 M2 VALIDATION PASSED: {passed} / 17")
print(f"FAILED: {failed} / 17")

sys_exit_code = 0 if passed == 17 and failed == 0 else 1
raise SystemExit(sys_exit_code)
