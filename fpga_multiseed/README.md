# FPGA placement-directive sensitivity (RF1)

## Evidence and reproduction

This supplementary experiment compares the five existing FPGA configurations (A, C, C1, C2, C3) with eight matched Vivado placer directives on the VC707, Virtex-7 XC7VX485T-2 (Vivado 2019.2). It uses the respective original RF1 project constraints and reuses the existing synthesis result for each CPU. The nominal clock settings are 137, 120, 138, 125 and 149 MHz, respectively. This is a placement-directive sweep, not eight independent random seeds; the legacy directory name is retained for continuity.

- [FPGA_multiseed.zip](FPGA_multiseed.zip): the unchanged original archive (40 runs, 240 reports, five per-CPU CSVs). Each run includes clock, timing summary, critical paths, route status, flat utilization and hierarchical utilization reports.
- [results.csv](results.csv): report-checked run-level results, including whole-design and CPU-subsystem utilization, timing status, and calculated performance.
- [summary.csv](summary.csv): per-CPU statistics.
- [verify.py](verify.py): standard-library Python 3.10+ verification and analysis; run `python fpga_multiseed/verify.py` from a complete repository checkout. Reads existing RF1 CoreMark and Embench measured cycles; regenerates both CSVs.
- [run_multiseed.tcl](run_multiseed.tcl), [export_multiseed.tcl](export_multiseed.tcl): consolidated project-mode replay and export scripts following the console procedure used for these runs. Source them in a **copy** of the corresponding RF1 Vivado project with synthesis and the original implementation completed; use `run_multiseed A` then `export_multiseed A C:/path/to/new/reports` (replace the CPU name for each core). They preserve the original clock configuration, reuse synthesis, enable default physical optimization, and vary the placer directive only. The consolidated wrappers have not been independently rerun in Vivado here; the archived reports are the actual run evidence.

The originally proposed directive names SpreadLogic_high/low were unsupported in the installed Vivado version; the completed experiment uses AltSpreadLogic_high/low. The eight actual directives are Default, Explore, ExtraNetDelay_high, ExtraNetDelay_low, AltSpreadLogic_high, AltSpreadLogic_low, AltSpreadLogic_medium and ExtraTimingOpt. All completed runs, including negative setup slack, are included.

## Results and interpretation

For each routed implementation, estimate the frequency from its CPU clock period and intra-clock setup slack: `F_est = 1000 / (period_ns - WNS_ns)` MHz. This is a slack-based estimate at the implemented constraint, not a newly attained or hardware-verified operating frequency. The global setup slack equals the CPU-domain setup slack in all 40 archived runs; the global hold slack can differ. Timing passes require no setup, hold or pulse-width violations across the design at the configured constraints. All 40 routed successfully; 30/40 meet those constraints. Reports show no internal unclocked register/latch pins or unconstrained maximum-delay endpoints, but 14 input and 9 output ports lack explicit I/O delay constraints.

| CPU | Timing passes | Estimated frequency range (MHz) | Median (MHz) | Median CoreMark speedup | Embench median geometric-mean speedup |
|---|---:|---:|---:|---:|---:|
| A | 7/8 | 133.636–141.004 | 139.609 | 1.0000 | 1.0000 |
| C | 7/8 | 119.890–125.676 | 121.501 | 0.9791 | 0.9485 |
| C1 | 6/8 | 135.833–141.985 | 138.947 | 1.0445 | 1.0452 |
| C2 | 6/8 | 121.773–128.502 | 126.422 | 0.9342 | 0.9268 |
| C3 | 4/8 | 143.575–154.464 | 149.065 | 0.9761 | 1.0290 |

The performance estimates use unchanged measured cycle counts and the estimated frequency for each run. A target is compared against A under the same placer directive: speedup = (cycles_A / cycles_target) × (F_est,target / F_est,A). The Embench geometric mean is computed over the 17 workloads separately for each directive; the table reports the median over eight directives. C1 has the shortest estimated CoreMark time under all eight matched directives, while C3's Embench geometric-mean speedup exceeds unity under six. These are sensitivity results, not new cycle measurements, a new verified-Fmax sweep, or proof of an optimal implementation. The frequency constraints differ by CPU and the directives are not independent random samples. The existing timing-closed operating points and manuscript primary comparisons remain unchanged.

Whole-design LUT/FF counts include debug logic; the separate subsystem columns come from the hierarchical `u_cpu_demo` row (processor, memories and local peripherals, excluding the external ILA/debug hub). No RTL source hash is contained in the multiseed report archive itself; the prior RF1 source and routed evidence remain in [the original evidence directory](../evidence/paper/).
