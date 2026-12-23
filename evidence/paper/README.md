# Primary FPGA evidence

[Repository home](../../README.md) · [Results map](../../docs/RESULTS.md) · [Provenance](../../docs/PROVENANCE.md)

## Captured counters

| Experiment | Comparison table | Raw archive |
|---|---|---|
| Embench-IoT RF1 targets (68 captures) | [Six-counter comparison](Embench_FPGA_validation.csv) | [ILA captures](Embench_FPGA_validation.zip) |
| CoreMark RF4 (five captures) | [Stall-metric comparison](CoreMark_RF4_validation.csv) | [ILA captures](CoreMark_RF4_validation.zip) |

CPU A baseline measurements and RF1 CoreMark totals are available in the [Embench baseline table](../../experiments/embench_1m/results/cpu_a_measured.csv) and [CoreMark results](../../experiments/coremark/results/coremark_iter10_results.csv). Some earlier measurements do not have individual captures. RF4 uses rising-edge write without internal same-cycle WB bypass. Checked-in FPGA projects and the source manifest cover RF1. The author-supplied [RF4 register-file module and substitution guide](../../rtl/register_file_variants/) describe the recovered RF4 RTL; original full RF4 project snapshots are not included.

## Final RF1 post-route timing and resources

[RF1 table](rf1.csv) provides the values for manuscript Table IV. Report excerpts retain timing, path-delay and hierarchy resource metrics. Full original reports for the selected operating points remain with the experiment owners; the subsequent [40-run placement archive](../../fpga_multiseed/) provides full reports for the placement study.

| CPU | Timing summary | Hierarchical utilization |
|---|---|---|
| A | [Report](CPU_A/timing_summary.rpt) | [Report](CPU_A/utilization_hierarchical.rpt) |
| C | [Report](CPU_C/timing_summary.rpt) | [Report](CPU_C/utilization_hierarchical.rpt) |
| C1 | [Report](CPU_C1/timing_summary.rpt) | [Report](CPU_C1/utilization_hierarchical.rpt) |
| C2 | [Report](CPU_C2/timing_summary.rpt) | [Report](CPU_C2/utilization_hierarchical.rpt) |
| C3 | [Report](CPU_C3/timing_summary.rpt) | [Report](CPU_C3/utilization_hierarchical.rpt) |

LUT and FF values cover the CPU subsystem alone (processor, memories, local peripherals; excluding external debug logic). Timing is for the routed instrumented design. Frequencies are timing-compliant operating points, not a proof of a global maximum. [design.sha256](design.sha256) identifies 130 RF1 SystemVerilog, XDC and IP configuration files with normalized LF line endings. The cleaned RTL layout updates only paths, preserving the original expected hashes and underlying design bytes. The manuscript revision retains the original paths.

## Verification

From the repository root:

```bash
python3 evidence/paper/verify.py
```

The verifier reads the saved ILA CSV radix metadata and the recorded `perf_done` sample (512), verifies archive and capture hashes, checks the counters and compares RF1 timing/resource metrics and source hashes. This verifies saved evidence; it does not perform FPGA measurements. [btfn.py](btfn.py) separately computes first-order BTFN estimates (VI-I) from compressed Spike traces with fixed stalls and frequencies.
