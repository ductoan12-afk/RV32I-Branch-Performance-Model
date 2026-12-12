# Early Conditional-Branch Resolution in Five-Stage RV32I Processors

**Differential Performance Prediction and Control–Data Hazard Coupling**

Research artifact accompanying the manuscript of the same title.

## 1. Overview

This artifact provides the trace-driven performance models, architectural configurations, benchmark inputs, experimental results, and hardware implementation materials used to study early conditional-branch resolution in five-stage, single-issue, in-order RV32I processors.

The study compares an execute-stage (EX) branch-resolution baseline with four decode-stage (ID) alternatives and evaluates three differential prediction models:

- **M0:** nominal control-hazard savings without differential data-stall correction.
- **M1:** differential prediction with static instruction-distance-based stall estimation.
- **M2:** differential prediction with dynamic pipeline timing and operand-readiness modeling.

The evaluation covers directed dependency tests, synthetic branch and dependency workloads, CoreMark, 17 Embench-IoT workloads, and cross-validation using Berkeley Sodor. It also examines control–data hazard coupling and the trade-off between cycle count and achievable FPGA clock frequency.

### Key results

The manuscript reports exact M2 cycle-count predictions for all 102 Embench-IoT target cases (68 custom RV32I FPGA cases and 34 Sodor RTL cases), and exact total-stall and conditional-branch-stall predictions for all 136 workload–configuration cases (85 custom RV32I and 51 Sodor). These counts exclude the baseline from cycle-count prediction accuracy but include it in stall validation. See Section 7 for the provenance of the corresponding records.

The model-based coupling analysis identifies 148,143 additional stall cycles across the 17 workloads when the taken-branch penalty decreases from two cycles to one under the studied C2 configuration with `rho = 0`. This offsets 6.17% of aggregate nominal cycle savings and up to 46.31% for an individual workload (nettle-sha256). The frequency-aware CoreMark evaluation identifies CPU C1 as the fastest of the five evaluated FPGA operating points, illustrating why a lower cycle count alone does not guarantee a lower execution time.

## 2. Repository structure

```text
.
├── architecture_config.py        # Architectural parameters and operand readiness
├── rv32i_decoder.py              # RV32I instruction decoding
├── trace_reader.py                # Instruction trace parsing and validation
├── spike_trace_extractor.py       # Spike commit-log conversion
├── model_m0.py                    # Nominal differential model
├── model_m1.py                    # Static-distance differential model
├── model_m2.py                    # Dynamic differential model
├── model_absolute.py              # Absolute cycle-count modeling
├── timing_analysis.py             # Cycle/frequency performance analysis
├── test_*.py                      # Unit tests
├── unit_test_results_final.log    # Final unit-test record
├── analyze_coremark_m1_error.py   # CoreMark M1 error analysis
├── coremark_m1_error_C*.csv       # Error-analysis results
├── analyze_control_data_coupling.py
├── verify_coupling_pattern.py
├── experiments/
│   ├── D1_dual_dependency/
│   ├── D2_data_hazard_masking/
│   ├── D3_control_hazard_masking/
│   ├── directed_dependency/
│   ├── synthetic_branch/
│   ├── synthetic_dependency/
│   ├── coremark/
│   ├── embench_1m/
│   └── control_data_coupling/
├── traces/spike/                  # Reference architectural traces
├── external_cores/sodor_validation/
│   ├── baseline_sodor_a/
│   ├── validated_sodor_c/
│   ├── validated_sodor_c2/
│   ├── benchmark_results*/
│   └── original_build_logs/
├── rtl/fpga/                      # Custom processor Vivado projects
└── fpga_timing/                   # Post-route timing evidence
```

### Mapping to manuscript results

The section, table and figure numbers below refer to the accompanying manuscript. Paths are relative to the repository root.

| Manuscript reference | Experimental result | Artifact location |
|---|---|---|
| §6.1.1; Fig. 5 | Synthetic branch workloads | `experiments/synthetic_branch/results/` |
| §6.1.2; Table 6 | Directed dependency tests | `experiments/directed_dependency/results/directed_dependency_results.csv`; `experiments/D1_*`, `experiments/D2_*`, `experiments/D3_*` |
| §6.1.3; Figs. 6–7 | Synthetic dependency and mixed-hazard workloads | `experiments/synthetic_dependency/results/` |
| §6.1.4; Fig. 8 | Register-file availability | `experiments/coremark/results/` (RF1/RF4 results) |
| §6.2.1; Tables 7–8 | CoreMark cycle and stall predictions | `experiments/coremark/results/`; `coremark_m1_error_C2.csv`, `coremark_m1_error_C3.csv` |
| §6.2.2; Fig. 9 and Table 9 | Embench-IoT prediction accuracy | `experiments/embench_1m/results/` (`cpu_a_measured.csv`, `predictions_summary.csv`, `fpga_validation_reconstructed.csv`) |
| §6.3; Table 10 | Sodor cross-validation | `external_cores/sodor_validation/benchmark_results_all_models/accuracy_summary.csv` and `predictions_summary.csv`; individual `benchmark_results*` validation directories |
| §6.4; Table 11 and Fig. 10 | Control–data hazard coupling | `experiments/control_data_coupling/`; `experiments/embench_1m/results/coupling/sensitivity.log` and `pattern_validation.log` |
| §6.5; Table 12 | Frequency-aware evaluation | `fpga_timing/`; `experiments/coremark/results/` |

The tree describes the research archive. Distribution of hardware and third-party materials is governed by Section 8.

## 3. Architectural configurations

| Processor | Conditional-branch resolution | Dedicated forwarding to ID | Nominal taken-branch penalty (cycles) |
|---|---|---|---:|
| A | EX | None | 3 |
| C | ID | EX, MEM, WB | 2 |
| C1 | ID | MEM, WB | 2 |
| C2 | ID | EX, WB | 2 |
| C3 | ID | WB | 2 |

JAL and JALR remain EX-stage operations in the custom processors. All configurations retain the common load-use interlock and EX-stage forwarding. Forwarding availability depends on both the selected path and the producer instruction type; the detailed rules are defined in `architecture_config.py`.

The register-file configurations are represented by effective same-cycle WB availability (`rho`):

| Register-file configuration | Write edge | Internal WB bypass | Effective WB availability |
|---|---|---|---:|
| RF1 | Rising | Yes | 1 |
| RF2 | Falling | Yes | 1 |
| RF3 | Falling | No | 1 |
| RF4 | Rising | No | 0 |

RF1–RF3 share the effective readiness behavior in the evaluated implementations. RF4 is represented by the `_RF4` architecture suffix. The Python differential CLI uses CPU A (RF1 behavior) as its baseline; its `--baseline-cycles` argument must refer to that configuration. RF4 stall estimates are also available through the corresponding architecture names.

For the Sodor cross-validation, the nominal taken-branch gaps are two cycles for SODOR_A and one cycle for SODOR_C and SODOR_C2; the jump gap is two cycles for all three. The Sodor scripts supply these architecture-specific parameters to the model.

## 4. Software and hardware requirements

| Component | Environment / tool |
|---|---|
| Python models and unit tests | Python 3, Linux or WSL, Bash; Python standard library |
| Benchmark build and reference execution | RISC-V GNU bare-metal toolchain (`riscv64-unknown-elf-*`), Spike (RV32I) |
| Batch execution and trace extraction | GNU command-line utilities, including `gzip` and `/usr/bin/time` |
| Sodor RTL simulation | Verilator 5.022, C++ build toolchain |
| Sodor source generation | Chipyard 1.15.0 and the archived Sodor source revisions |
| Custom FPGA implementation | Xilinx Vivado 2019.2; VC707, `xc7vx485tffg1761-2` |

The Python prediction workflow operates on architectural traces and a reference baseline cycle count. It does not require Vivado, a physical FPGA, or a target RTL simulation. Hardware tools are required for independent hardware measurements and RTL reconstruction.

## 5. Running the prediction models

Execute the following commands from the repository root. Preserve the archived results by performing batch regeneration in a separate working copy.

### 5.1 Unit tests

```bash
python3 -m unittest discover -s . -p 'test_*.py' -v
```

The archived final test record (`unit_test_results_final.log`) reports **93/93 passing tests**. Coverage includes instruction decoding, trace handling, ROI boundaries, operand readiness, architecture configurations, prediction models, and timing analysis.

### 5.2 Prepare instruction traces

The models accept CSV traces with the header:

```csv
index,pc,instr,taken,marker
```

Indices are consecutive, addresses and instruction words are hexadecimal, and branch outcomes and ROI markers follow the conventions implemented by `trace_reader.py` and `spike_trace_extractor.py`. Marker-based measurement excludes the START and STOP instructions from the retired-instruction count while accounting for the effective timing costs at the measurement boundaries.

Extract compressed traces while retaining the original archives:

```bash
find traces/spike -type f -name '*.csv.gz' -print0 |
while IFS= read -r -d '' f; do
    [ -f "${f%.gz}" ] || gzip -dk "$f"
done
```

### 5.3 Example: Embench aha-mont64

The reference cycle count for this workload is 1,307,255, recorded in `experiments/embench_1m/results/cpu_a_measured.csv`.

```bash
TRACE=traces/spike/embench_1m/aha-mont64.csv
BASELINE=1307255

python3 model_m0.py "$TRACE" --baseline-cycles "$BASELINE"
python3 model_m1.py "$TRACE" --baseline-cycles "$BASELINE"
python3 model_m2.py "$TRACE" --baseline-cycles "$BASELINE"
```

The archived M2 reference results for the five primary configurations are:

| CPU | Cycles | Total stalls | Conditional-branch stalls |
|---|---:|---:|---:|
| A | 1,307,255 | 0 | 0 |
| C | 1,194,598 | 0 | 0 |
| C1 | 1,204,136 | 9,538 | 9,538 |
| C2 | 1,247,996 | 53,398 | 53,398 |
| C3 | 1,266,996 | 72,398 | 72,398 |

CPU A's cycle count is a model input; the other four cycle counts are target predictions. The primary configurations correspond to RF1 behavior. The CLI also prints the `_RF4` configurations; their stall estimates are useful for availability studies, but their cycle outputs with an RF1 baseline must not be interpreted as RF4-baseline differential validation.

M1 and M2 report total stalls, branch stalls, STOP-boundary stalls, differential stall cost, predicted cycles and CPI. For a short directed trace, the additional `--detail C2` option of `model_m2.py` displays the dynamic instruction timeline. Consult `python3 model_m2.py --help` for the command-line interface.

## 6. Experimental workflows

### 6.1 Directed and synthetic workloads

The `D1_*`, `D2_*` and `D3_*` directories contain directed tests for dual dependencies, data-hazard masking, and control-hazard masking. The `directed_dependency/results/` directory contains consolidated results. The `synthetic_branch/` and `synthetic_dependency/` directories contain the controlled workloads, generated program images and associated prediction and evaluation materials.

Use the corresponding archived traces and CPU A baseline counts with the commands in Section 5. The workload-specific result tables preserve the comparison between the nominal, static and dynamic models.

### 6.2 CoreMark

`experiments/coremark/` contains the benchmark source, platform adaptation, FPGA and Spike build materials, and result files. The evaluated workload uses ten iterations with a marker-defined measurement interval.

After trace extraction, execute:

```bash
python3 model_m2.py traces/spike/coremark_iter10.csv \
    --baseline-cycles 12340213
```

M0 and M1 use the same trace and baseline input. The root-level `analyze_coremark_m1_error.py` and `coremark_m1_error_C2.csv` / `coremark_m1_error_C3.csv` support the analysis of static-distance estimation errors.

### 6.3 Embench-IoT

`experiments/embench_1m/` contains the benchmark sources, support code, platform port, calibration factors, compiled programs and results. The evaluation comprises 17 workloads, with CPU A as the measured reference architecture.

Run the batch prediction workflow from the repository root after extracting the traces:

```bash
bash experiments/embench_1m/run_models_all.sh
```

The batch script reads the CPU A reference measurements and the recorded Spike consistency check, and executes M0, M1 and M2 for each workload. Individual prediction outputs are stored in `experiments/embench_1m/results/predictions/`. The archived consolidated table, `predictions_summary.csv` in the parent results directory, is a separate reference for comparison; the batch runner generates individual logs rather than this table.

### 6.4 Berkeley Sodor cross-validation

The Sodor archive contains the baseline and two ID-branch-resolution variants, including source snapshots, generated RTL, testbenches, source revision information and validation results.

From the repository root, after extracting the Embench traces:

```bash
cd external_cores/sodor_validation

# Build the three benchmark simulators from the archived RTL.
bash build_sodor_all.sh

# Execute the functional and reference-trace checks.
bash run_all_sodor_a.sh
bash run_all_sodor_c.sh
bash run_all_sodor_c2.sh
```

The build script accepts a `VERILATOR` environment variable pointing to a specific executable; otherwise it uses `verilator` from PATH. The archived Verilator version is recorded in `verilator_version.txt`. Building from the generated RTL avoids regenerating the design in Chipyard. The `create_sodor_c*.py` source-generation scripts are intended for a matching Chipyard source workspace.

The benchmark runners use the existing Spike ELF programs, convert them to memory images with `prepare_image.py`, and compare the simulation trace with the architectural reference using `compare_trace.py`. Inspect the per-benchmark functional and trace-validation records in the results directories.

To regenerate the consolidated model comparison using the archived Sodor prediction and RTL-validation tables:

```bash
python3 predict_sodor_all_models.py
```

The output tables are located in `benchmark_results_all_models/`. This comparison uses the stored RTL-validation results and existing M2 predictions alongside the model computations performed by the script; it is distinct from rerunning RTL simulation.

### 6.5 Control–data hazard coupling

The coupling study uses the C2 forwarding configuration to isolate the effect of the nominal branch gap and effective same-cycle WB availability. It compares nominal gaps of one, two and three cycles under both register-file availability settings.

The analysis scripts are `analyze_control_data_coupling.py` and `verify_coupling_pattern.py`. The directed case and workload-level results are preserved under `experiments/control_data_coupling/` and `experiments/embench_1m/results/coupling/`. The archived pattern-validation record reports 17/17 matching workload-level checks and 148,143 additional modeled stalls for the coupled case. These are model-based sensitivity results, rather than a separate FPGA measurement campaign.

### 6.6 FPGA implementation and timing

The custom processor projects are organized under `rtl/fpga/CPU_*`. Open the corresponding `.xpr` project in Vivado 2019.2, generate the required IP products using the project configuration, and use the VC707 board constraints. The CPU_C3 directory retains the original project filename containing `CPU_C4`.

Program images are loaded into instruction memory through the UART loader. Performance counters are observed at the benchmark measurement boundary using Vivado ILA.

The following timing-compliant operating points are documented by the archived post-route reports:

| Processor | Clock frequency (MHz) |
|---|---:|
| A | 137 |
| C | 120 |
| C1 | 138 |
| C2 | 125 |
| C3 | 149 |

The directories under `fpga_timing/` contain the corresponding timing reports and retained implementation evidence. Execution time is obtained by dividing the cycle count by the operating clock frequency. These frequencies describe the documented implementations and operating points, rather than a device-independent maximum frequency.

## 7. Data provenance and interpretation

The artifact distinguishes architectural traces, model predictions, reference measurements and validation records. For the custom Embench-IoT evaluation, `cpu_a_measured.csv` contains measured baseline counters and `predictions_summary.csv` contains model outputs. All 68 target configurations were validated using Vivado ILA, with exact agreement between the observed FPGA counters and M2 predictions, as reported by the researcher.

`fpga_validation_reconstructed.csv` summarizes those reported matches using the corresponding M2 values; raw target ILA captures were not retained. The reconstructed table is not an independent measurement reference for computing prediction accuracy. Independent Sodor simulation counters are preserved in the `sodor_*_validation.csv` tables. The FPGA timing reports document the reported operating points.

## 8. Licensing and third-party software

- **CoreMark:** the Apache License 2.0 and CoreMark Acceptable Use Agreement are preserved in `experiments/coremark/src/LICENSE.md`. The benchmark trademark and reporting conditions remain applicable.
- **Embench-IoT:** the original GNU GPL v3 text is preserved in `experiments/embench_1m/COPYING`. Redistribution of corresponding source, modifications and compiled programs is subject to the applicable licenses and source-distribution requirements.
- **Berkeley Sodor:** the upstream BSD-style three-clause license is preserved in `external_cores/sodor_validation/LICENSE`. Copyright notices and applicable licenses of dependencies remain in force.
- **Vivado:** Xilinx/AMD IP, generated outputs and design checkpoints are subject to the applicable vendor terms. Recreate IP products using the licensed Vivado environment; distribute vendor-generated materials only where permitted.

Third-party components retain their original licenses. No repository-wide license is granted by this README. Distribution of original research code and hardware designs is subject to the rights holders' authorization.

