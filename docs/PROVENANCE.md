# Data provenance and limitations

[Repository home](../README.md) · [Results map](RESULTS.md) · [Reproduction](REPRODUCE.md)

## Measurement and modeling records

| Record | Source and interpretation |
|---|---|
| Custom FPGA RF1 Embench targets | 68 independently saved ILA captures (17 workloads × four targets). Six counters are checked: cycles, total stalls, conditional-branch stalls, retired instructions, conditional branches and taken branches. The latter three are compared with CPU A; the first three with M2. |
| FPGA CPU A baseline and RF1 CoreMark | Archived counter tables. Individual original captures are not available for all earlier experiments. |
| RF4 CoreMark | Five saved ILA captures, with both stall metrics compared against the archived FPGA and M2 totals. RF4 models use rising-edge write without internal same-cycle WB bypass. The public project snapshots and source manifest cover RF1. The author supplied the [RF4 register-file RTL](../rtl/register_file_variants/) and confirmed the same single-module substitution for all five CPUs; the original complete RF4 project snapshots and contemporaneous RF4 source hashes are not included. |
| Sodor | Independent RTL cycle/stall counters and per-workload architectural trace checks against Spike. |
| Final RF1 implementation | Numerical excerpts from post-route timing and hierarchical resource reports, plus 130 RF1 source/configuration hashes. Full report archives from the placement sweep are separate. |
| Placement sensitivity | Forty routed implementations (8 placer directives per CPU); 30 meet their respective constraints. Frequencies and execution times derived from slack are estimates, not new hardware-verified clocks. The directives are not independent random seeds. No RTL hash is embedded in the raw sweep archive. |
| Runtime | Original 17-workload table: all evaluated M2 configurations versus one Sodor C2 simulation. Normalization requires the configuration count; the author confirmed ten RF1/RF4 configurations on the same host as the Verilator run; the source table alone does not record that count, exact hardware or commands. See [measurement context](../runtime/MEASUREMENT_CONTEXT.md). |
| SKY130 pre-layout | Supplied Yosys 0.72/ABC netlists, scripts and tables. No routed parasitics or placed SRAMs. Recipe and time-unit ambiguities are documented in the [ASIC notes](../asic_sky130/README.md). |
| SKY130 global routing | Separate experiment in manuscript Section VI-H: Yosys 0.38, OpenROAD 2.0, SRAM-interface timing, 45 runs. The [original supplementary archive](../asic_sky130_openroad/ARCHIVE_NOTES.md) preserves the supplied run scripts, RTL wrappers, netlists, reports, and power evidence of the corrected 124.7 MHz baseline. The preliminary archive must not be used in its place. |

The older [reconstructed FPGA validation table](../experiments/embench_1m/results/fpga_validation_reconstructed.csv) is preserved for historical provenance only. It reconstructs observations from model values; it is not independent measurement evidence. Use the [capture-derived comparison](../evidence/paper/Embench_FPGA_validation.csv).

## Interpretation

- A timing-closed FPGA operating point is the selected implemented clock with nonnegative setup and hold slack, not a technology-independent maximum. LUT and FF counts cover the CPU subsystem (processor, memories and local peripherals; exclude the external ILA/debug hub); timing is for the instrumented routed design.
- The differential model is exact within its specified control-gap, operand-readiness, interlock, in-order advancement and shared residual-cost assumptions. Aggregate counters alone cannot establish instruction-by-instruction identity on FPGA. Sodor adds independent trace checks.
- The coupling sweep changes modeled gaps and effective WB availability. It is not a hardware measurement of every gap and register-file setting. The first-order BTFN estimate freezes stalls and operating frequencies and is not a hardware predictor implementation.
- The placement-directive reports preserve negative-slack runs and missing explicit I/O delay constraints. See [FPGA sensitivity methods](../fpga_multiseed/README.md).
- The ASIC pre-layout source tables and design files are retained unchanged. The script-to-recipe correspondence, unit labels and library provenance require care; the supplementary documentation explains these limitations.
- The OpenROAD study estimates timing after global routing with SRAM-interface delays, rather than a fully laid-out SRAM-containing SoC or measured silicon. Synthesized cell area excludes physical-design additions; power uses gate-level activity at 100 MHz. The [archive guide](../asic_sky130_openroad/ARCHIVE_NOTES.md) records original file provenance and rerun prerequisites.

## Integrity

Run `python3 tools/verify_artifact.py` at the repository root (Python 3.10+). The source manifest normalizes CRLF to LF, while the supplementary manifest hashes original bytes. Avoid changing line endings during checkout (e.g. use `git -c core.autocrlf=false clone ...` on Windows if necessary). The verifier checks saved records and derived key tables, including the 45-run OpenROAD evidence, and reruns directed/synthetic model predictions; it does not reexecute hardware or ASIC implementation runs. See [artifact status](ARTIFACT_STATUS.md).

Archived result values and the original design-source hashes are preserved. The RF1 directory cleanup relocates the manifested SystemVerilog, XDC and XCI files without altering their bytes, updates the manifest paths, and revises the Vivado project metadata. Non-research demonstration files are excluded from the cleaned layout; the original project snapshots remain available in Git history. The relocated projects have not yet been rerun in Vivado. The evidence synchronized at commit [92bed9d](https://github.com/ductoan12-afk/RV32I-Branch-Performance-Model/commit/92bed9dba1ac892655942e592ad2d5bafdaa43c6) and the placement/runtime/pre-layout archives at [1cc788e](https://github.com/ductoan12-afk/RV32I-Branch-Performance-Model/commit/1cc788e12d0d102fc665e954481c311a8f804a05) remain available through Git history.

## Software and distribution terms

- **CoreMark:** [Apache License 2.0 and CoreMark Acceptable Use Agreement](../experiments/coremark/src/LICENSE.md); benchmark trademark and reporting conditions apply.
- **Embench-IoT:** [GNU GPL v3](../experiments/embench_1m/COPYING); redistribution is subject to applicable licensing and corresponding-source requirements.
- **Berkeley Sodor:** [Upstream BSD-style three-clause license](../external_cores/sodor_validation/LICENSE); dependency notices remain in force.
- **Vivado:** Xilinx/AMD IP and design outputs are subject to applicable vendor terms. Recreate IP products using the licensed environment and distribute vendor materials only where permitted.

No repository-wide license is granted here. Distribution of original research code and hardware designs is subject to the rights holders' authorization.
