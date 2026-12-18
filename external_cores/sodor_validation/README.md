# Berkeley Sodor cross-validation

[Repository home](../../README.md) · [Results map](../../docs/RESULTS.md) · [Reproduction guide](../../docs/REPRODUCE.md)

The independent five-stage core is generated through Chipyard 1.15.0 and evaluated with Sodor-specific control gaps. SODOR_A resolves in EX (two-cycle taken gap); SODOR_C and SODOR_C2 resolve in ID (one-cycle gap). All use a two-cycle jump gap.

| Core | Source and generated RTL | Independent validation | Model predictions |
|---|---|---|---|
| SODOR_A | [Baseline](baseline_sodor_a/) | [Validation](benchmark_results/sodor_a_validation.csv) | [Predictions](benchmark_results/sodor_a_predictions.csv) |
| SODOR_C | [ID variant](validated_sodor_c/) | [Validation](benchmark_results_c/sodor_c_validation.csv) | [Predictions](benchmark_results_c/sodor_c_predictions.csv) |
| SODOR_C2 | [Reduced-forwarding ID variant](validated_sodor_c2/) | [Validation](benchmark_results_c2/sodor_c2_validation.csv) | [Predictions](benchmark_results_c2/sodor_c2_predictions.csv) |

[Consolidated predictions](benchmark_results_all_models/predictions_summary.csv) and [accuracy summary](benchmark_results_all_models/accuracy_summary.csv) cover 34 target cycle cases and 51 workload–configuration cases for each stall metric. Per-workload RTL and trace-check logs are in the respective benchmark result directories.

Use [build_sodor_all.sh](build_sodor_all.sh) and the three `run_all_sodor_*.sh` scripts to rerun the RTL checks. [predict_sodor_all_models.py](predict_sodor_all_models.py) uses the archived validation/prediction records for the consolidated comparison. See [runtime comparison](../../runtime/) for the later Sodor C2 runtime rerun. Upstream [license](LICENSE) applies.
