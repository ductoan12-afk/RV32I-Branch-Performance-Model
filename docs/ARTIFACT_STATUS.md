# Artifact availability and reproducibility status

[Repository home](../README.md) · [Results map](RESULTS.md) · [Reproduction](REPRODUCE.md)

The submitted manuscript's commit remains accessible unchanged. The reorganized snapshot retains the independent captures, numerical results and five RF1 design source manifests. Archive verification is distinct from rerunning synthesis, simulation or board measurements.

| Scope | Available evidence | Outstanding prerequisite / qualification |
|---|---|---|
| FPGA RF1 | Five projects; 130 manifested design/configuration files; 68 RF1 target ILA captures; baseline and CoreMark tables; final timing reports; 40 placement reports | Relocated projects require Vivado 2019.2 rerun; original raw captures for all historical baseline, RF1 CoreMark and directed/synthetic tests are not in this snapshot. The author deferred retrieval of the 17 CPU A Embench ILA captures; the measured baseline table remains available. |
| RF4 | Five CoreMark ILA captures, RF1/RF4 model settings, and [author-supplied RF4 register-file RTL and substitution instructions](../rtl/register_file_variants/) | Author confirms only the register-file module differs from RF1 RTL for the five CPUs. Original complete RF4 project snapshots / historical source hashes and fresh Vivado rerun are not available. |
| FPGA board replay | Loader RTL, archived HEX images and FPGA ELFs; [consolidated UART loading tool](REPRODUCE.md#uart-program-loading) based on author-supplied original CoreMark and Embench senders | Original full Embench host binaries have not yet been compared with the independently regenerated ELF images; fresh board run is outstanding. |
| Model replay | Models, compressed Spike traces and tests | Full benchmark replay needs sufficient time and RAM; small traces are included in the quick checks. |
| Embench rebuild / Spike regeneration | Sources, ports, archived binaries, traces and original [marker DTB/DTS](../experiments/marker_smoke/) | GCC 10.2.0 and Picolibc package 1.7.4-1 with SHA-256 are documented in [toolchain setup](TOOLCHAIN.md). A fresh rebuild and exact compiler distribution hash remain outstanding; build/Spike scripts accept external paths. |
| Sodor | Source, generated RTL, archived validation/predictions and trace-check logs | A fresh Verilator simulation requires the specified toolchain; archive checks do not replace it. |
| Runtime | 17-workload table; author-confirmed ten configurations on one host | Exact host specifications and original timing commands remain unspecified. |
| SKY130 global routing (Section VI-H; Table V in the 28 December draft) | [Original 45-run archive](../asic_sky130_openroad/ARCHIVE_NOTES.md): all RTL wrappers, synthesis scripts/statistics, netlists, OpenROAD scripts/logs/summaries, run and summary tables, power records | Archive checks verify SRAM constraints, slack-derived frequencies, matched speedups, synthesized area and reported power/energy. A fresh OpenROAD rerun requires external PDK/platform files and path adaptation; global routing is not detailed-route sign-off. |
| Separate SKY130 pre-layout | Original Yosys/ABC archive, netlists, scripts and tables retained unchanged | Not Table V; recipe/units/library limitations in [ASIC README](../asic_sky130/README.md). |

No missing measurement has been generated, imputed or relabeled as independent evidence.
