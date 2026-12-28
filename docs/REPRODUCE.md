# Reproduction guide

[Repository home](../README.md) · [Results map](RESULTS.md) · [Provenance](PROVENANCE.md)

## 1. Environment

| Activity | Requirements |
|---|---|
| Verify archived evidence and run Python models | Python 3.10+ (standard library); Linux/WSL or Windows Python for archive verification |
| Benchmark build and reference traces | RISC-V GNU bare-metal toolchain (`riscv64-unknown-elf-*`), Spike RV32I; Bash and GNU utilities including gzip and /usr/bin/time |
| Berkeley Sodor RTL simulation | Verilator 5.022 and C++ toolchain (archived evaluation); Verilator 5.054 for the supplied Sodor C2 rerun |
| Sodor source regeneration | Chipyard 1.15.0 and matching archived source revisions |
| FPGA implementation and measurements | Vivado 2019.2, Xilinx VC707 (`xc7vx485tffg1761-2`), UART and ILA |
| SKY130 implementation and gate-level power | Yosys 0.38, OpenROAD 2.0, SKY130 HD typical library and OpenROAD-flow-scripts platform files; Verilator 5 for activity |

Run commands from the repository root unless stated otherwise. Preserve compressed traces and original experimental records. Use a separate working copy for full regeneration of result tables or hardware runs.

## 2. Verify saved results

```bash
python3 tools/verify_artifact.py
```

This cross-platform command checks the five RF1 project layouts, runs the model unit tests, final evidence verifier, placement-report verifier, runtime-counter verifier and SKY130 archive verifier, checks the supplementary file hashes, and compares regenerated placement tables to the archived tables without overwriting them. Expected counts: 98 model unit tests (93 original and 5 additional) and 11 offline UART tests; 68 RF1 target and five RF4 captures; 130 RF1 source/configuration hashes; 40 routed FPGA runs; 45 SKY130 global-routing records and five power records; 17 runtime workload comparisons; 23 small trace replays (276 target predictions); 51 archived Sodor trace comparisons; recomputed Table III and break-even metrics.

Individual commands, if needed:

```bash
python3 -m unittest discover -s models -p 'test_*.py' -v
python3 -m unittest discover -s tools/tests -p 'test_*.py' -v
python3 evidence/paper/verify.py
python3 runtime/verify.py
# Regenerates CSVs in place: use only in a working copy.
python3 fpga_multiseed/verify.py
```

## 3. Model configuration

The [architecture module](../models/architecture_config.py) specifies control gaps, forwarding and operand-readiness rules. CPU A resolves conditional branches in EX, while C, C1, C2 and C3 resolve in ID. Their taken-branch gaps are 3/2 cycles; all five retain a three-cycle jump gap, common EX forwarding and the load-use interlock.

| Register file | Write edge | Internal WB bypass | Effective same-cycle WB availability (rho) |
|---|---|---|---:|
| RF1 | Rising | Yes | 1 |
| RF2 | Falling | Yes | 1 |
| RF3 | Falling | No | 1 |
| RF4 | Rising | No | 0 |

RF1–RF3 share effective readiness behavior in these implementations. The `_RF4` architecture suffix denotes rho = 0. The author-supplied [RF4 register-file module and substitution guide](../rtl/register_file_variants/) document the single RTL change for all five custom cores. By default the differential CLI uses CPU A with RF1 behavior and reports the five RF1 configurations. Use `--baseline-config A_RF4` only with a measured RF4 baseline cycle count. The opt-in `--all-configs` reproduces the historical ten-configuration reporting mode against a single baseline; RF4 output with an RF1 baseline is not RF4-baseline differential validation.

SODOR_A uses a two-cycle taken-branch gap; SODOR_C and SODOR_C2 use one cycle. All three use a two-cycle jump gap. Sodor prediction scripts supply these separate architecture parameters.

## 4. Run prediction models

The trace CSV header is `index,pc,instr,taken,marker`. Indices are consecutive, addresses and words are hexadecimal, and ROI markers use the trace reader/extractor conventions. START and STOP are excluded from the ROI retired count; relevant boundary timing costs are modeled.

The Python model CLIs read compressed CSV directly. Extract traces only for workflows that require uncompressed CSV (including the historical Sodor and coupling scripts), retaining compressed copies (Bash):

```bash
find traces/spike -type f -name '*.csv.gz' -print0 |
while IFS= read -r -d '' f; do
    [ -f "${f%.gz}" ] || gzip -dk "$f"
done
```

For the Embench-IoT aha-mont64 example, the CPU A baseline is 1,307,255 cycles.

```bash
TRACE=traces/spike/embench_1m/aha-mont64.csv.gz
BASELINE=1307255
python3 models/model_m0.py "$TRACE" --baseline-cycles "$BASELINE"
python3 models/model_m1.py "$TRACE" --baseline-cycles "$BASELINE"
python3 models/model_m2.py "$TRACE" --baseline-cycles "$BASELINE"
```

Expected M2 RF1 results:

| Core | Cycles | Total stalls | Conditional-branch stalls |
|---|---:|---:|---:|
| A (input baseline) | 1,307,255 | 0 | 0 |
| C | 1,194,598 | 0 | 0 |
| C1 | 1,204,136 | 9,538 | 9,538 |
| C2 | 1,247,996 | 53,398 | 53,398 |
| C3 | 1,266,996 | 72,398 | 72,398 |

M1 and M2 also report STOP-boundary stalls and CPI. `python3 models/model_m2.py --help` lists the interface; use `--detail C2` on a short directed trace to inspect its dynamic timeline.

## 5. Workload workflows

**Directed and synthetic.** Use the [workload index](../experiments/README.md) and the matching baseline counts in the archived results. The same model interface applies to the corresponding traces.

**CoreMark.** The measurement uses ten iterations inside the marker-defined ROI. Using the archived compressed trace:

```bash
python3 models/model_m2.py traces/spike/coremark_iter10.csv.gz --baseline-cycles 12340213
```

M0 and M1 accept the same baseline and trace. [CoreMark materials](../experiments/coremark/) include sources, ports and build results. The [M1 error analysis](../experiments/coremark/analyze_coremark_m1_error.py) and [C2](../experiments/coremark/results/coremark_m1_error_C2.csv) / [C3](../experiments/coremark/results/coremark_m1_error_C3.csv) CSVs support error attribution.

**Embench-IoT.** The model runner accepts compressed traces:

```bash
bash experiments/embench_1m/run_models_all.sh
```

The runner uses the CPU A measurements and Spike consistency check; individual prediction logs are generated under `results/predictions/`. The consolidated [predictions_summary.csv](../experiments/embench_1m/results/predictions_summary.csv) is a separate archived comparison. See [Embench materials](../experiments/embench_1m/).

**Control–data coupling.** The [coupling directory](../experiments/control_data_coupling/) links the analysis scripts and recorded directed/workload validation. These are model-based variations of branch gap and register-file availability, not independent FPGA measurements.

**BTFN.** With the original compressed traces in place:

```bash
python3 evidence/paper/btfn.py
```

This counts conditional-branch mispredictions in the ROI and applies the fixed-stall/frequency first-order model (VI-I).

To replay the benchmark predictions without rewriting archived tables (potentially long-running):
```bash
python3 tools/replay_models.py --benchmark aha-mont64
python3 tools/replay_models.py            # all 17 Embench workloads
python3 tools/replay_models.py --coremark # RF1 CoreMark
```
The archived ELF metadata identifies GCC 10.2.0 and RV32I 2.0 in sampled FPGA/Spike Embench and CoreMark builds. The original environment reports GCC 10.2.0, and the recovered Picolibc package is version 1.7.4-1. See [toolchain setup and package checksum](TOOLCHAIN.md). For rebuilding, provide `PICOLIBC_ROOT` if not using the documented default; for regenerating traces, set `SPIKE` (see [Embench build notes](../experiments/embench_1m/)). The runner uses the original [marker DTB](../experiments/marker_smoke/spike_marker.dtb) by default; the matching [decompiled DTS](../experiments/marker_smoke/spike_marker.dts) is included. The archived program images and compressed traces allow model replay without those prerequisites.

## 6. Independent Sodor simulation

After extracting Embench traces, use a working copy of [the Sodor archive](../external_cores/sodor_validation/):

```bash
cd external_cores/sodor_validation
bash build_sodor_all.sh
bash run_all_sodor_a.sh
bash run_all_sodor_c.sh
bash run_all_sodor_c2.sh
python3 predict_sodor_a.py
python3 predict_sodor_c.py
python3 predict_sodor_c2.py
python3 predict_sodor_all_models.py
```

The build script accepts a `VERILATOR` environment variable or uses the executable from PATH. The archived RTL can be built without regenerating Chipyard. The runners use Spike ELF inputs, produce memory images via `prepare_image.py`, and compare architectural traces via `compare_trace.py`. The consolidated model prediction step uses stored RTL-validation results; it is distinct from the RTL rerun. See per-core result logs and [consolidated accuracy tables](../external_cores/sodor_validation/benchmark_results_all_models/).

## 7. FPGA implementation

1. Select a CPU from the [FPGA RTL index](../rtl/fpga/) and open its `CPU_*.xpr` in Vivado 2019.2 using a working copy.
2. Regenerate the clock-wizard and instruction-memory IP products. Do not modify the clock configuration, RTL or VC707 XDC constraints if reproducing Table IV.
3. The default simulation top is a marker-based counter test (A and C) or the configuration-specific interaction suite (C1–C3). Select the dependency test tops in the same simulation fileset to exercise directed hazards.
4. Run synthesis and implementation and inspect setup/hold slack, clocks and hierarchical subsystem utilization. Check the counter signals at the ROI boundary using ILA.
5. To repeat a board workload, use the [UART loading procedure](#uart-program-loading) below. To recreate an RF4 variant, follow the [RF4 substitution guide](../rtl/register_file_variants/) on a separate copy of the corresponding RF1 project. The recovered module has not been rerun in Vivado.

Run `python3 tools/verify_rtl_layout.py` for a static project-reference and clock check. The relocated RF1 projects have not yet been opened or rerun in Vivado. For exact provenance, use the manuscript's [commit 92bed9d](https://github.com/ductoan12-afk/RV32I-Branch-Performance-Model/tree/92bed9dba1ac892655942e592ad2d5bafdaa43c6); it retains the original project hierarchy.

| CPU | Documented timing-compliant operating frequency |
|---|---:|
| A | 137 MHz |
| C | 120 MHz |
| C1 | 138 MHz |
| C2 | 125 MHz |
| C3 | 149 MHz |

Use [final RF1 report excerpts](../evidence/paper/) for Table IV. The [placement-directive sensitivity workflow](../fpga_multiseed/) compares eight directives for each CPU using its original constraints. These estimates do not replace the operating points above. The consolidated Tcl wrappers document the console procedure; they have not themselves been rerun in Vivado.

### UART program loading

Use [tools/uart_load.py](../tools/uart_load.py), the single consolidated tool based on the author's CoreMark and Embench senders. Install pyserial for hardware use: `python -m pip install pyserial`. The shared VC707 loader accepts ASCII `LOAD`, a 32-bit little-endian word count and the program words in little-endian order (maximum 8192 words, 115200 baud, 8N1, no flow control). Program the appropriate CPU bitstream, reset and release reset, then arm the ILA completion trigger (`perf_done`). The loader does not return an ACK.

**CoreMark (10 iterations):** from the repository root (replace COM4 as needed):

```bash
python tools/uart_load.py experiments/coremark/build_fpga/iter_10/coremark_iter10.hex --expected-words 3913 --port COM4
```

**Embench-IoT:** use the complete original binary if available, or regenerate it from the archived FPGA ELF. Do not load the isolated `.text.bin` section. Example:

```bash
riscv64-unknown-elf-objcopy -O binary experiments/embench_1m/build_fpga/aha-mont64/aha-mont64.elf aha-mont64.bin
python tools/uart_load.py aha-mont64.bin --port COM4 --expect-embench-pass --log results/CPU_A/aha-mont64_uart.txt
```

The recovered qrduino image is 15715 bytes; use explicit `--pad-bin` to append one zero byte when converting that ELF. The other 16 recovered ELF images have whole-word lengths. The original complete host-side images have not been compared against the regenerated bytes. The Embench runner waits up to 180 seconds by default; `--timeout` and `--idle-timeout` adjust the receive limits. Directed and synthetic workloads use the same command with their archived HEX files. Add `--dry-run` to validate the packet without opening a serial port.

Inspect both functional status and ILA ROI counters for actual results. Eleven offline UART unit tests, the archived CoreMark HEX and the regenerated 17 Embench packets (qrduino with explicit padding) passed validation; no fresh board run was performed.

## 8. SKY130 implementation archive

The [SKY130 global-routing archive](../asic_sky130_openroad/ARCHIVE_NOTES.md) contains the supplied 45 runs, SRAM-interface timing scripts, synthesized RTL/netlists and activity-based power reports. To check archived evidence without reimplementing the designs:

```bash
python3 asic_sky130_openroad/verify.py
```

This checks log and CSV consistency, matched CoreMark speedup, synthesized area and nominal/low-data-activity power records. For a fresh flow, use a separate working copy, install the stated tools and SKY130 HD platform files, and adapt the original machine-specific paths. See the [archive guide](../asic_sky130_openroad/ARCHIVE_NOTES.md). The [pre-layout synthesis archive](../asic_sky130/) is a distinct study, not the manuscript's global-routing evidence.
