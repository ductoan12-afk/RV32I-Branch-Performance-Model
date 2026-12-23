# CoreMark

[Experiment index](../README.md) · [Results map](../../docs/RESULTS.md)

Ten iterations are measured within the marker-defined ROI. The same workload supplies the cycle counts used for forwarding and break-even comparisons.

| Record | Role |
|---|---|
| [RF1 results](results/coremark_iter10_results.csv) | FPGA cycle/stall measurements, predictions, CPI and estimated execution time (Table II) |
| [Register-file results](results/coremark_register_file_results.csv) | RF1/RF4 stall validation |
| [RF4 register-file RTL](../../rtl/register_file_variants/) | Author-confirmed single-module substitution |
| [Data notes](results/coremark_data_notes.md) | Measurement provenance |
| [RF4 independent captures](../../evidence/paper/CoreMark_RF4_validation.csv) | Five saved ILA measurements and comparisons |
| [FPGA build](build_fpga/iter_10/), [Spike build](build_spike/iter_10/) | Program builds |
| [CoreMark source](src/), [compressed trace](../../traces/spike/coremark_iter10.csv.gz) | Workload and reference trace |

From repository root: `python3 models/model_m2.py traces/spike/coremark_iter10.csv.gz --baseline-cycles 12340213`. See [reproduction](../../docs/REPRODUCE.md).

[M1 error attribution script](analyze_coremark_m1_error.py) and archived [C2](results/coremark_m1_error_C2.csv) / [C3](results/coremark_m1_error_C3.csv) results are included.

To load the archived CoreMark FPGA HEX via UART, see the [FPGA UART loading guide](../../docs/REPRODUCE.md#uart-program-loading).
