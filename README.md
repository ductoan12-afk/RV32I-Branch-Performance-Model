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

All five retain common EX-stage forwarding, the load-use interlock and EX-stage JAL/JALR resolution. See the [reproduction guide](docs/REPRODUCE.md) for model assumptions and the [register-file variants](rtl/register_file_variants/) for RF1/RF4.

## Key results

| Evaluation | Result | Evidence |
|---|---|---|
| Embench-IoT differential cycle prediction | M2 exact in **102/102** target cases (68 FPGA + 34 Sodor) | [FPGA captures](evidence/paper/Embench_FPGA_validation.csv), [Sodor results](external_cores/sodor_validation/benchmark_results_all_models/) |
| Total and conditional-branch stalls | M2 exact in **136/136** cases for each metric, including baselines | [FPGA baseline](experiments/embench_1m/results/cpu_a_measured.csv), [model tables](experiments/embench_1m/results/predictions_summary.csv), [Sodor results](external_cores/sodor_validation/benchmark_results_all_models/) |
| Control–data coupling | 148,143 additional modeled holds; 6.17% of nominal saving offset for C2 at the studied gap change with no internal WB bypass | [Coupling analysis](experiments/control_data_coupling/) |
| CoreMark, FPGA RF1 | C minimizes CPI; C1 minimizes estimated time (85.55 ms at 138 MHz, 5.02% below A) | [CoreMark results](experiments/coremark/results/coremark_iter10_results.csv), [RF1 timing](evidence/paper/rf1.csv) |
| FPGA placement sensitivity | 40 routed implementations across eight matched directives per core; 30 meet their original clock constraints | [Placement sensitivity](fpga_multiseed/) |
| SKY130 global routing | 45 implementations (5 cores × 3 SRAM timing models × 3 clock targets); baseline median 124.7 MHz; no ID-resolution variant is faster than A in matched CoreMark time estimates | [Summary](asic_sky130_openroad/results/openroad_sram_table_v3.csv), [run-level evidence](asic_sky130_openroad/results/openroad_sram_runs_v2.csv), [archive guide](asic_sky130_openroad/ARCHIVE_NOTES.md) |
| Model runtime | M2: 5.94 µs per trace instruction per configuration (10 author-confirmed configurations); Verilator/Sodor C2: 3.99 µs per trace instruction | [Runtime data and scope](runtime/README.md) |

The exactness results apply to the evaluated workloads and pipeline assumptions. FPGA operating-point time estimates use measured cycle counts and documented clocks; FPGA placement sensitivity and SKY130 use slack-derived frequency estimates.

**ASIC evidence:** [asic_sky130_openroad/](asic_sky130_openroad/) is the source of the manuscript's global-routing results, including SRAM-interface constraints, netlists, logs and power/energy data. [asic_sky130/](asic_sky130/) is a separate preliminary study using four Yosys/ABC pre-layout recipes without SRAM-interface timing constraints; it is not the source of the manuscript's ASIC table.

## Start here

- [Results and evidence map](docs/RESULTS.md): locate the supporting files for each manuscript result.
- [Reproduction guide](docs/REPRODUCE.md): run model predictions and reproduce experiments.
- [Provenance and limitations](docs/PROVENANCE.md): interpret measurements, estimates, source history and software terms.
- [Artifact status](docs/ARTIFACT_STATUS.md): check evidence availability and rerun prerequisites.

## Quick verification

Python 3.10 or newer is sufficient for the archive checks (standard library; no FPGA or simulator needed). Clone or download the complete repository and run from its root:

```bash
git -c core.autocrlf=false clone https://github.com/ductoan12-afk/RV32I-Branch-Performance-Model.git
cd RV32I-Branch-Performance-Model
python3 tools/verify_artifact.py
```

The verifier runs model and offline UART tests, checks RTL project references and source hashes, validates archived FPGA and Sodor counters, replays small traces, checks the 40 FPGA placement and 45 SKY130 global-routing records, and verifies runtime arithmetic and supplementary SHA-256 hashes. It does not rerun hardware measurements or full RTL/physical-design flows. See the [verification scope](docs/REPRODUCE.md#2-verify-saved-results) for detailed counts.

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

## Scope and citation

Cite the accompanying manuscript and the exact repository commit used. The original artifact snapshot and subsequent additions are documented in [provenance](docs/PROVENANCE.md). Third-party materials retain their respective licenses; see [software and distribution terms](docs/PROVENANCE.md#software-and-distribution-terms).
