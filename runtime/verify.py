import csv
from decimal import Decimal
from pathlib import Path

with Path(__file__).with_name("m2_vs_verilator.csv").open(newline="") as f:
    rows = list(csv.DictReader(f))
if len(rows) != 17 or len({r["benchmark"] for r in rows}) != 17:
    raise ValueError("Expected 17 unique workloads")
for r in rows:
    if not (r["sodor_c2_cycles_rerun"] == r["sodor_c2_cycles_archived"] == r["m2_pred"]
            and r["stall_rerun"] == r["stall_archived"]):
        raise ValueError(f"Mismatch: {r['benchmark']}")
for key in ("trace_instr", "m2_s_all_configs", "verilator_s_sodor_c2"):
    print(key, sum(Decimal(r[key]) for r in rows))
print("PASS: 17/17 recorded cycle and stall comparisons.")
