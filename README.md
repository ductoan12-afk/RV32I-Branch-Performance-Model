# Cycle–Frequency Tradeoff of Early Branch Resolution in Five-Stage RV32I Processors: Exact Differential Prediction on FPGA and SKY130

Research artifact accompanying the manuscript by Xuan Thanh Pham, Duc Toan Nguyen, Trung Kien Vu, Ngoc Duy Hien Lai, and Van Thai Le. This repository contains the prediction models, architectural traces, RTL implementations, benchmark materials and experimental evidence for a controlled comparison of five-stage, single-issue, in-order RV32I pipelines.

## Overview

The study predicts the cycle-count difference between a measured EX-resolution baseline and four ID-resolution alternatives. It compares three models: **M0** (nominal control-gap saving), **M1** (static instruction distance) and **M2** (dynamic operand readiness).

| Core | Conditional branch resolves in | Forwarding to ID | Taken-branch gap |
|---|---|---|---:|
| A | EX | — | 3 |
| C | ID | EX, MEM, WB | 2 |
| C1 | ID | MEM, WB | 2 |
| C2 | ID | EX, WB | 2 |
| C3 | ID | WB | 2 |

All five retain common EX-stage forwarding, the load-use interlock and EX-stage JAL/JALR resolution. For the author-confirmed RF4 register-file substitution, see [register-file variants](rtl/register_file_variants/). For register-file policies, Sodor parameters and detailed model assumptions, see [Reproduction guide](docs/REPRODUCE.md).

## Key results

| Evaluation | Result | Evidence |
|---|---|---|
| Embench-IoT differential cycle prediction | M2 exact in **102/102** target cases (68 FPGA + 34 Sodor) | [FPGA captures](evidence/paper/Embench_FPGA_validation.csv), [Sodor results](external_cores/sodor_validation/benchmark_results_all_models/) |
| Total and conditional-branch stalls | M2 exact in **136/136** cases for each metric, including baselines | [FPGA baseline](experiments/embench_1m/results/cpu_a_measured.csv), [model tables](experiments/embench_1m/results/predictions_summary.csv), [Sodor results](external_cores/sodor_validation/benchmark_results_all_models/) |
| Control–data coupling | 148,143 additional modeled holds; 6.17% of nominal saving offset for C2 at the studied gap change with no internal WB bypass | [Coupling analysis](experiments/control_data_coupling/) |
| CoreMark, FPGA RF1 | C minimizes CPI; C1 minimizes estimated time (85.55 ms at 138 MHz, 5.02% below A) | [CoreMark results](experiments/coremark/results/coremark_iter10_results.csv), [RF1 timing](evidence/paper/rf1.csv) |
| FPGA placement sensitivity | 40 routed implementations across eight matched directives per core; 30 meet their original clock constraints | [Placement sensitivity](fpga_multiseed/) |
| SKY130 global routing | 45 implementations with SRAM-interface timing constraints; no ID-resolution variant exceeds A in matched CoreMark execution-time estimates | [SKY130 results](asic_sky130_openroad/results/openroad_sram_table_v3.csv), [run-level evidence](asic_sky130_openroad/ARCHIVE_NOTES.md) |

The exactness results apply to the evaluated workloads and pipeline assumptions, not to arbitrary processors. Execution-time comparisons use measured cycle counts and the documented operating frequencies; the placement-sensitivity study instead uses slack-derived estimates.

## ASIC evidence and runtime scope

- **SKY130 global-routing study:** [asic_sky130_openroad/](asic_sky130_openroad/) contains the manuscript's official ASIC evidence (Section VI-H, SKY130 table): 45 runs (five cores × three SRAM timing models × three clock targets), synthesized netlists, OpenROAD logs and power/energy records. The median baseline frequency is 124.6883 MHz. See the [archive guide](asic_sky130_openroad/ARCHIVE_NOTES.md) and [summary table](asic_sky130_openroad/results/openroad_sram_table_v3.csv).
- **Separate SKY130 preliminary study:** [asic_sky130/](asic_sky130/) preserves four Yosys/ABC pre-layout recipes without SRAM-interface timing constraints. These are not the manuscript's global-routing results; core rankings can differ.
- **M2 runtime:** the researcher confirmed that the archived total covers ten configurations (A, C, C1, C2 and C3 under RF1 and RF4) on the same host as the single Sodor C2 Verilator run. The 17-workload totals give 5.94 µs per trace instruction per configuration for M2 and 3.99 µs per trace instruction for Verilator. See [runtime normalization and limitations](runtime/MEASUREMENT_CONTEXT.md) and [the original table](runtime/m2_vs_verilator.csv).
- **FPGA placement sensitivity:** the [original 40-run report archive](fpga_multiseed/FPGA_multiseed.zip), [run-level data](fpga_multiseed/results.csv), [summary](fpga_multiseed/summary.csv) and [verification workflow](fpga_multiseed/) support the placement experiment in Section VI-F. These results are separate from SKY130.

## Start here

| Resource | Purpose |
|---|---|
| [FPGA RTL and projects](rtl/fpga/) | Browse each CPU's sources, tests and Vivado project directly |
| [Results and evidence map](docs/RESULTS.md) | Locate the files behind each experimental result, table and figure |
| [Reproduction guide](docs/REPRODUCE.md) | Run the models, extract traces, reproduce benchmarks and rerun RTL |
| [Data provenance and limitations](docs/PROVENANCE.md) | Distinguish independent measurements, model estimates and archival data; software terms |
| [Artifact status](docs/ARTIFACT_STATUS.md) | Evidence availability and outstanding reproduction prerequisites |
| [Verification workflow](#quick-verification) | Check model tests, archived counters, timing records and supplementary file integrity |

## Quick verification

Python 3.10 or newer is sufficient for the archive checks (standard library; no FPGA or simulator needed). Clone or download the complete repository and run from its root:

```bash
git -c core.autocrlf=false clone https://github.com/ductoan12-afk/RV32I-Branch-Performance-Model.git
cd RV32I-Branch-Performance-Model
python3 tools/verify_artifact.py
```

The workflow checks the five RF1 project layouts, runs 98 model unit tests (93 original plus 5 interface/trace tests) and 11 offline UART tests, checks the saved 68 Embench RF1 and five CoreMark RF4 captures, validates recorded counters and final RF1 evidence, replays 23 small traces (276 target predictions), checks 51 archived Sodor trace comparisons and recomputes manuscript metrics, verifies the 40 FPGA placement runs, the 45 SKY130 global-routing records and the runtime table, and checks the supplementary SHA-256 manifest. It does not rerun FPGA measurements, Sodor RTL or OpenROAD. Derived placement statistics are regenerated in a temporary directory and compared with the archived tables.

For a small standalone model example after cloning (Linux/WSL shell):

```bash
python3 models/model_m2.py traces/spike/embench_1m/aha-mont64.csv.gz --baseline-cycles 1307255
```

To replay the three models against the archived benchmark prediction tables, use `python3 tools/replay_models.py --benchmark aha-mont64`. See the [reproduction guide](docs/REPRODUCE.md) for the full workflows.

## Repository layout

| Location | Contents |
|---|---|
| [models/](models/) | M0–M2, architecture definitions, trace processing and unit tests |
| [experiments/](experiments/) | Directed, synthetic, CoreMark, Embench-IoT and coupling workloads; sources and results |
| [traces/spike/](traces/spike/) | Architectural reference traces, including compressed benchmark traces |
| [rtl/fpga/](rtl/fpga/) | Five RF1 CPU designs with a consistent research-only source layout |
| [external_cores/sodor_validation/](external_cores/sodor_validation/) | Independent Sodor RTL, testbenches, scripts and validation records |
| [evidence/paper/](evidence/paper/) | Raw ILA capture archives, comparison tables, final FPGA timing excerpts and source checksums |
| [fpga_multiseed/](fpga_multiseed/) | FPGA placement-directive sensitivity reports, analysis and replay scripts |
| [runtime/](runtime/) | M2 and Verilator runtime comparison |
| [asic_sky130_openroad/](asic_sky130_openroad/) | Manuscript SKY130 global-routing data, SRAM constraints, 45 run records and power analysis |
| [asic_sky130/](asic_sky130/) | Separate preliminary SKY130 pre-layout synthesis and timing cross-check |
| [fpga_timing/](fpga_timing/) | Earlier FPGA timing report archive, retained for provenance |
| [docs/](docs/) | Evidence map, workflows and provenance |
| [tools/](tools/) | Unified archive verification |

The manuscript cites [commit 92bed9d](https://github.com/ductoan12-afk/RV32I-Branch-Performance-Model/tree/92bed9dba1ac892655942e592ad2d5bafdaa43c6). The current main branch reorganizes the FPGA source directories and model code, removes legacy demo-only files, improves replay and verification workflows, and includes the supplementary OpenROAD evidence and runtime normalization; it preserves all 130 manifested design/configuration file contents and numerical evidence. The original snapshot remains accessible at the cited commit. The [FPGA index](rtl/fpga/) describes the layout and distinguishes static checks from a Vivado rerun.

## Scope and citation

The [provenance notes](docs/PROVENANCE.md) describe the available evidence, including the distinction between the SKY130 pre-layout archive and the manuscript's separate global-routing ASIC study. Cite the accompanying manuscript and the exact repository commit used for evaluation. Third-party materials retain their respective licenses; see [software and distribution terms](docs/PROVENANCE.md#software-and-distribution-terms).
