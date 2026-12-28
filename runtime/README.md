# M2 and Verilator runtime measurements

[m2_vs_verilator.csv](m2_vs_verilator.csv) is the unchanged supplied runtime table for the 17 Embench-IoT workloads. It records total M2 time across the evaluated configurations and Verilator time for one Sodor C2 configuration, together with the archived and rerun cycle/stall counts. These timings have different scopes; the raw time ratio is not a like-for-like simulator speedup.

The original measurements total 28,181,452 trace instructions, 1,672.840 s for M2 across configurations and 112.358 s for Verilator on Sodor C2. In the supplied table, every rerun cycle count matches both the archived count and M2 prediction, and all rerun stall counts match the archived counts (17/17 each). The trace-instruction denominator should not be silently replaced with FPGA retired-instruction counts.

## Runtime normalization

On 23 December 2026, the researcher confirmed that M2 was timed across **ten configurations** (the five cores A, C, C1, C2 and C3 under each of RF1 and RF4) on the same host as the single Sodor C2 Verilator run. This is author-confirmed measurement context, not a field in the original CSV.

| Metric | Calculation | Value |
|---|---|---:|
| M2, all configurations | 1,672.840 s × 10^6 / 28,181,452 | 59.36 µs/trace instruction |
| M2, per configuration | 1,672.840 s × 10^6 / (28,181,452 × 10) | 5.94 µs/trace instruction/configuration |
| Verilator, Sodor C2 | 112.358 s × 10^6 / 28,181,452 | 3.99 µs/trace instruction |

These rounded values reproduce the runtime comparison in Section VI-D. See [measurement context](MEASUREMENT_CONTEXT.md). The raw M2 total is not a like-for-like speedup comparison. The CSV is unchanged; precise host hardware, original command lines and per-configuration timing logs are not available in this archive.

Run `python3 runtime/verify.py` from the repository root to check the archived counters, aggregate times and normalized values. This is an arithmetic and archive check, not a new timing experiment.
