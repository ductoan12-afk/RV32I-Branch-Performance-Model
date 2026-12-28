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
keys = ("trace_instr", "m2_s_all_configs", "verilator_s_sodor_c2")
totals = {key: sum(Decimal(r[key]) for r in rows) for key in keys}
for key in keys:
    print(key, totals[key])
# Author-confirmed measurement context (23 Dec 2026), not inferred from the CSV:
# five cores (A, C, C1, C2, C3) under two RF policies (RF1, RF4).
configs = 10
n = totals["trace_instr"]
m2_us = totals["m2_s_all_configs"] * Decimal(10**6) / n
m2_per_config_us = m2_us / configs
verilator_us = totals["verilator_s_sodor_c2"] * Decimal(10**6) / n
for value, expected in ((m2_us, "59.36"), (m2_per_config_us, "5.94"),
                        (verilator_us, "3.99")):
    if value.quantize(Decimal("0.01")) != Decimal(expected):
        raise ValueError(f"Runtime normalization mismatch: {value} != {expected}")
print(f"m2_configurations (author-confirmed): {configs}")
print(f"M2 all configurations (us/trace instruction): {m2_us:.2f}")
print(f"M2 per configuration (us/trace instruction/configuration): {m2_per_config_us:.2f}")
print(f"Verilator Sodor C2 (us/trace instruction): {verilator_us:.2f}")
print("PASS: 17/17 recorded cycle and stall comparisons; runtime arithmetic verified.")
