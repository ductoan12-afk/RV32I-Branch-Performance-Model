# Results and evidence map

[Repository home](../README.md) · [Reproduction](REPRODUCE.md) · [Provenance](PROVENANCE.md)

The links below identify the numerical evidence and the associated workflow. Manuscript references follow the paper structure, including the 28 December 2026 IEEE Access draft, titled *Cycle–Frequency Tradeoff of Early Branch Resolution in Five-Stage RV32I Processors: Exact Differential Prediction on FPGA and SKY130*.

## Architecture, models and methodology (Sections III–V)

| Manuscript reference | Artifact |
|---|---|
| III; Table I; Figs. 1–2 | [Architecture definitions](../models/architecture_config.py), [five FPGA RTL configurations](../rtl/fpga/) |
| IV-A–IV-F | [M0](../models/model_m0.py), [M1](../models/model_m1.py), [M2](../models/model_m2.py), [absolute model](../models/model_absolute.py), [trace reader](../models/trace_reader.py), [unit-test record](../models/tests/unit_test_results_final.log) |
| IV-G | [Coupling method and pattern analysis](../experiments/control_data_coupling/) |
| V-A–V-B | [Workloads](../experiments/), [Spike traces and ROI schema](../traces/spike/), [reproduction guide](REPRODUCE.md) |
| V-C | [Sodor architecture, simulation and trace checks](../external_cores/sodor_validation/) |
| V-D | [FPGA prediction tables](../experiments/embench_1m/results/predictions_summary.csv), [Sodor accuracy summary](../external_cores/sodor_validation/benchmark_results_all_models/accuracy_summary.csv) |
| V-E | [FPGA projects](../rtl/fpga/), [post-route timing and resources](../evidence/paper/) |
| V-F | [SKY130 global-routing flow and SRAM models](../asic_sky130_openroad/ARCHIVE_NOTES.md), [original scripts](../asic_sky130_openroad/scripts/). |

## Experimental results (Section VI)

| Manuscript reference | Result | Primary record | Supporting inputs or analysis |
|---|---|---|---|
| VI-A; Fig. 3 | Directed hazards and synthetic branch/dependency workloads | [Directed results](../experiments/directed_dependency/results/directed_dependency_results%20%281%29.csv), [branch results](../experiments/synthetic_branch/results/VI_C1_synthetic_branch_results.csv), [dependency results](../experiments/synthetic_dependency/results/VI_C2_synthetic_dependency_results.csv) | [Traces](../traces/spike/), [workload index](../experiments/) |
| VI-B | Register-file availability (RF1/RF4) | [CoreMark register-file results](../experiments/coremark/results/coremark_register_file_results.csv) | [RF4 RTL](../rtl/register_file_variants/), [five RF4 capture checks](../evidence/paper/CoreMark_RF4_validation.csv), [raw archive](../evidence/paper/CoreMark_RF4_validation.zip) |
| VI-C; Table II | CoreMark RF1: cycle counts, stalls, prediction errors and execution time | [CoreMark results](../experiments/coremark/results/coremark_iter10_results.csv) | [CoreMark materials](../experiments/coremark/), [RF1 frequencies](../evidence/paper/rf1.csv) |
| VI-D; Table III; Fig. 4 | FPGA and Sodor prediction accuracy | [68 FPGA target captures](../evidence/paper/Embench_FPGA_validation.csv), [Sodor model comparison](../external_cores/sodor_validation/benchmark_results_all_models/predictions_summary.csv) | [Raw FPGA captures](../evidence/paper/Embench_FPGA_validation.zip), [CPU A baseline](../experiments/embench_1m/results/cpu_a_measured.csv), [M0/M1/M2 predictions](../experiments/embench_1m/results/predictions_summary.csv), [Sodor accuracy](../external_cores/sodor_validation/benchmark_results_all_models/accuracy_summary.csv) |
| VI-D (runtime) | Python M2 and compiled Sodor C2 timing | [Runtime table](../runtime/m2_vs_verilator.csv) | [Measurement scope and verification](../runtime/), [ten-configuration normalization](../runtime/MEASUREMENT_CONTEXT.md) |
| VI-E; Fig. 5 | Control–data hazard coupling | [Workload sensitivity log](../experiments/embench_1m/results/coupling/sensitivity.log), [pattern validation](../experiments/control_data_coupling/pattern_validation.log) | [Coupling scripts and directed case](../experiments/control_data_coupling/) |
| VI-F; Table IV; Fig. 6 | FPGA timing, resources and CoreMark execution time | [RF1 timing/resource table](../evidence/paper/rf1.csv), [CoreMark results](../experiments/coremark/results/coremark_iter10_results.csv) | [Final report excerpts](../evidence/paper/), [earlier reports](../fpga_timing/) |
| VI-G; Fig. 7 | Break-even operating frequency | [CoreMark results](../experiments/coremark/results/coremark_iter10_results.csv), [Embench baseline](../experiments/embench_1m/results/cpu_a_measured.csv), [Embench target counts](../evidence/paper/Embench_FPGA_validation.csv) | Apply Eq. (12), with [documented frequencies](../evidence/paper/rf1.csv) |
| VI-H; Table V | SKY130 implementation after global routing | [Summary](../asic_sky130_openroad/results/openroad_sram_table_v3.csv), [45 runs](../asic_sky130_openroad/results/openroad_sram_runs_v2.csv) | [Implementation reports](../asic_sky130_openroad/runs/), [power reports](../asic_sky130_openroad/power/), [archive guide](../asic_sky130_openroad/ARCHIVE_NOTES.md) |
| VI-I; Table VI | First-order BTFN estimates | [BTFN analysis script](../evidence/paper/btfn.py) | [Spike traces](../traces/spike/), [CoreMark results](../experiments/coremark/results/coremark_iter10_results.csv) |
| VI-J; Table VII | Comparison with published RV32 cores | [CoreMark results](../experiments/coremark/results/coremark_iter10_results.csv), [RF1 resource data](../evidence/paper/rf1.csv) | External core metrics follow the manuscript's references; benchmark protocols differ |

## Additional analysis

| Study | Result files | Evidence and method |
|---|---|---|
| Placement-directive sensitivity (40 FPGA implementations) | [Run-level results](../fpga_multiseed/results.csv), [summary](../fpga_multiseed/summary.csv) | [Original reports](../fpga_multiseed/FPGA_multiseed.zip), [method](../fpga_multiseed/). Slack-derived estimates are separate from Table IV operating points. |
| SKY130 pre-layout synthesis sensitivity | [Recipes](../asic_sky130/asic_sky130_recipes.csv), [break-even estimates](../asic_sky130/asic_sky130_breakeven.csv), [sweep](../asic_sky130/asic_sky130_sweep.csv) | [Netlists and scripts](../asic_sky130/); this distinct flow has no physical placement or routed parasitics. See its provenance notes before interpreting the tables. |

## Validity and interpretation (Section VII)

See [provenance](PROVENANCE.md) for measurement scope, placement variation, ASIC evidence status and model assumptions.

## Reading the validation counts

- **102 target cycle cases:** four FPGA targets × 17 workloads + two Sodor targets × 17 workloads. Baseline cycle counts are inputs, not target predictions.
- **136 stall cases per metric:** five FPGA configurations × 17 workloads + three Sodor configurations × 17 workloads. Total stalls and conditional-branch stalls are distinct metrics.
- The **ten CoreMark register-file cases** and **20 directed target cases** are separate from the Embench totals.
- The 68 FPGA target records include raw ILA captures. Earlier CPU A baseline and RF1 CoreMark counters are archived tables. Sodor adds independent RTL counters and architectural trace comparisons.

For outstanding prerequisites, see [artifact status](ARTIFACT_STATUS.md). For the exact procedure used to check each archive, see [Verification and reproduction](REPRODUCE.md). For qualifications on measured and estimated quantities, see [Provenance](PROVENANCE.md).
