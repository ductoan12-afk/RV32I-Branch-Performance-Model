# M2 and Verilator runtime measurements

[m2_vs_verilator.csv](m2_vs_verilator.csv) is the unchanged supplied runtime table for the 17 Embench-IoT workloads. It records total M2 time across the evaluated configurations and Verilator time for one Sodor C2 configuration, together with the archived and rerun cycle/stall counts. These timings have different scopes; the raw time ratio is not a like-for-like simulator speedup.

The original measurements total 28,181,452 trace instructions, 1,672.840 s for M2 across configurations and 112.358 s for Verilator on Sodor C2. In the supplied table, every rerun cycle count matches both the archived count and M2 prediction, and all rerun stall counts match the archived counts (17/17 each). The trace-instruction denominator should not be silently replaced with FPGA retired-instruction counts.

Run `python runtime/verify.py` from the repository root to check the table and print aggregate timings. This verifies the recorded values, not a fresh runtime measurement; the CSV alone does not specify host hardware, measurement commands, or the number of M2 configurations.
