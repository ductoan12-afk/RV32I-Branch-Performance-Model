# Embench-IoT

[Experiment index](../README.md) · [Results map](../../docs/RESULTS.md)

Seventeen workloads provide the independent FPGA and Sodor comparison. Each workload uses a measured CPU A baseline for custom-core differential prediction.

| Record | Role |
|---|---|
| [Baseline FPGA counters](results/cpu_a_measured.csv) | Measured CPU A input |
| [Spike consistency check](results/cpu_a_spike_check.txt) | Baseline architectural counter agreement |
| [Prediction summary](results/predictions_summary.csv) | M0/M1/M2 results for five custom cores |
| [RF1 target capture comparisons](../../evidence/paper/Embench_FPGA_validation.csv) | Independent target observations |
| [Raw target ILA archive](../../evidence/paper/Embench_FPGA_validation.zip) | 68 saved captures |
| [Coupling sensitivity](results/coupling/sensitivity.log) | Model-based sweep |
| [Sodor validation](../../external_cores/sodor_validation/) | Independent RTL comparison |
| [Spike traces](../../traces/spike/embench_1m/) | Compressed architectural inputs |

[Source](src/), [FPGA builds](build_fpga/), [Spike builds](build_spike/), [calibration](calibration/), [platform port](port/) and [support](support/) are included.

With archived compressed or extracted traces, run `bash experiments/embench_1m/run_models_all.sh` from repository root in a working copy. The runner emits individual logs, not a new consolidated summary. The older [reconstructed table](results/fpga_validation_reconstructed.csv) is retained for provenance only and is not independent measurement evidence.

## Rebuild and regenerate traces

Archived traces are sufficient for model replay. For FPGA loading, use a complete original binary or convert the archived FPGA ELF (not the isolated text section); see the [UART loading guide](../../docs/REPRODUCE.md#uart-program-loading). Archived ELF metadata identifies GCC 10.2.0 in the sampled FPGA/Spike binaries (aha-mont64 and crc32); see [toolchain evidence](../../docs/TOOLCHAIN.md). The exact GCC build, Picolibc revision and marker DTB are outstanding provenance items. To rebuild with your own compatible environment (not a claim of bit-identical binaries):

```bash
PICOLIBC_ROOT=/path/to/picolibc-install bash experiments/embench_1m/build_1m_all.sh
SPIKE=spike SPIKE_DTB=/path/to/original-marker.dtb bash experiments/embench_1m/run_spike_1m_all.sh
```
Use a separate working copy; the scripts generate build files and traces. The original DTB must support the measurement marker address and memory map.
