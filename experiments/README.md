# Benchmark experiments

[Repository home](../README.md) · [Results map](../docs/RESULTS.md) · [Reproduction](../docs/REPRODUCE.md)

| Workload group | Program materials | Results |
|---|---|---|
| Directed | [D1 dual dependency](D1_dual_dependency/), [D2 data masking](D2_data_hazard_masking/), [D3 control masking](D3_control_hazard_masking/) | [Directed tests](directed_dependency/) |
| Synthetic branch | [SB01–SB10](synthetic_branch/) | [Branch-density results](synthetic_branch/results/VI_C1_synthetic_branch_results.csv) |
| Synthetic dependency | [SD01–SD08](synthetic_dependency/) | [Dependency results](synthetic_dependency/results/VI_C2_synthetic_dependency_results.csv) |
| CoreMark | [Ten-iteration experiment](coremark/) | [RF1 table](coremark/results/coremark_iter10_results.csv), [RF1/RF4 table](coremark/results/coremark_register_file_results.csv) |
| Embench-IoT | [17-workload experiment](embench_1m/) | [Baseline counts](embench_1m/results/cpu_a_measured.csv), [predictions](embench_1m/results/predictions_summary.csv), [independent captures](../evidence/paper/Embench_FPGA_validation.csv) |
| Control–data coupling | [Directed and trace-replay study](control_data_coupling/) | [Pattern validation](control_data_coupling/pattern_validation.log), [sensitivity](embench_1m/results/coupling/sensitivity.log) |

The corresponding architectural traces are indexed in [traces/spike/](../traces/spike/). Program sources, generated images and recorded outputs are retained at their original paths.
