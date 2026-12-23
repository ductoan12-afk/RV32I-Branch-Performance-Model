# Runtime normalization

The researcher confirmed on 23 December 2026 that the recorded M2 time in [m2_vs_verilator.csv](m2_vs_verilator.csv) covers ten configurations (five RF1 and five RF4), on the same host used for the single Sodor C2 Verilator run.

| Measurement | Calculation | Normalized time |
|---|---|---:|
| M2 | 1,672.840 s / (28,181,452 trace instructions × 10 configurations) | 5.94 µs/instruction/configuration |
| Verilator | 112.358 s / 28,181,452 trace instructions | 3.99 µs/instruction |

These reproduce the manuscript's rounded values. The raw total-time ratio is not a like-for-like simulator speedup. Exact host hardware and original timing command lines remain unspecified. The original table and its original [README](README.md) are unchanged.
