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

Run commands from the repository root unless stated otherwise. Preserve compressed traces and original experimental records. Use a separate working copy for full regeneration of result tables or hardware runs.

## 2. Verify saved results

```bash
python3 tools/verify_artifact.py
```

This cross-platform command checks the five RF1 project layouts, runs the model unit tests, final evidence verifier, placement-report verifier and runtime-counter verifier, checks the supplementary file hashes, and compares regenerated placement tables to the archived tables without overwriting them. Expected counts: 93 unit tests; 68 RF1 target and five RF4 captures; 130 RF1 source/configuration hashes; 40 routed FPGA runs; 17 runtime workload comparisons.

Individual commands, if needed:

```bash
python3 -m unittest discover -s . -p 'test_*.py' -v
python3 evidence/paper/verify.py
python3 runtime/verify.py
# Regenerates CSVs in place: use only in a working copy.
python3 fpga_multiseed/verify.py
```

## 3. Model configuration

The [architecture module](../architecture_config.py) specifies control gaps, forwarding and operand-readiness rules. CPU A resolves conditional branches in EX, while C, C1, C2 and C3 resolve in ID. Their taken-branch gaps are 3/2 cycles; all five retain a three-cycle jump gap, common EX forwarding and the load-use interlock.

| Register file | Write edge | Internal WB bypass | Effective same-cycle WB availability (rho) |
|---|---|---|---:|
| RF1 | Rising | Yes | 1 |
| RF2 | Falling | Yes | 1 |
| RF3 | Falling | No | 1 |
| RF4 | Rising | No | 0 |

RF1–RF3 share effective readiness behavior in these implementations. The `_RF4` architecture suffix denotes rho = 0. The differential CLI uses CPU A with RF1 behavior as its baseline; with an RF1 cycle-count input, the printed RF4 cycle outputs are not RF4-baseline differential validation. RF4 stall estimations can still be evaluated with the corresponding architecture.

SODOR_A uses a two-cycle taken-branch gap; SODOR_C and SODOR_C2 use one cycle. All three use a two-cycle jump gap. Sodor prediction scripts supply these separate architecture parameters.

## 4. Run prediction models

The trace CSV header is `index,pc,instr,taken,marker`. Indices are consecutive, addresses and words are hexadecimal, and ROI markers use the trace reader/extractor conventions. START and STOP are excluded from the ROI retired count; relevant boundary timing costs are modeled.

Extract benchmark traces while retaining compressed copies (Bash):

```bash
find traces/spike -type f -name '*.csv.gz' -print0 |
while IFS= read -r -d '' f; do
    [ -f "${f%.gz}" ] || gzip -dk "$f"
done
```

For the Embench-IoT aha-mont64 example, the CPU A baseline is 1,307,255 cycles.

```bash
TRACE=traces/spike/embench_1m/aha-mont64.csv
BASELINE=1307255
python3 model_m0.py "$TRACE" --baseline-cycles "$BASELINE"
python3 model_m1.py "$TRACE" --baseline-cycles "$BASELINE"
python3 model_m2.py "$TRACE" --baseline-cycles "$BASELINE"
```

Expected M2 RF1 results:

| Core | Cycles | Total stalls | Conditional-branch stalls |
|---|---:|---:|---:|
| A (input baseline) | 1,307,255 | 0 | 0 |
| C | 1,194,598 | 0 | 0 |
| C1 | 1,204,136 | 9,538 | 9,538 |
| C2 | 1,247,996 | 53,398 | 53,398 |
| C3 | 1,266,996 | 72,398 | 72,398 |

M1 and M2 also report STOP-boundary stalls and CPI. `python3 model_m2.py --help` lists the interface; use `--detail C2` on a short directed trace to inspect its dynamic timeline.

## 5. Workload workflows

**Directed and synthetic.** Use the [workload index](../experiments/README.md) and the matching baseline counts in the archived results. The same model interface applies to the corresponding traces.

**CoreMark.** The measurement uses ten iterations inside the marker-defined ROI. After extracting traces:

```bash
python3 model_m2.py traces/spike/coremark_iter10.csv --baseline-cycles 12340213
```

M0 and M1 accept the same baseline and trace. [CoreMark materials](../experiments/coremark/) include sources, ports and build results. The [M1 error analysis](../analyze_coremark_m1_error.py) and [C2](../coremark_m1_error_C2.csv) / [C3](../coremark_m1_error_C3.csv) CSVs support error attribution.

**Embench-IoT.** After extracting traces:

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

## 6. Independent Sodor simulation

After extracting Embench traces, use a working copy of [the Sodor archive](../external_cores/sodor_validation/):

```bash
cd external_cores/sodor_validation
bash build_sodor_all.sh
bash run_all_sodor_a.sh
bash run_all_sodor_c.sh
bash run_all_sodor_c2.sh
python3 predict_sodor_all_models.py
```

The build script accepts a `VERILATOR` environment variable or uses the executable from PATH. The archived RTL can be built without regenerating Chipyard. The runners use Spike ELF inputs, produce memory images via `prepare_image.py`, and compare architectural traces via `compare_trace.py`. The consolidated model prediction step uses stored RTL-validation results; it is distinct from the RTL rerun. See per-core result logs and [consolidated accuracy tables](../external_cores/sodor_validation/benchmark_results_all_models/).

## 7. FPGA implementation

1. Select a CPU from the [FPGA RTL index](../rtl/fpga/) and open its `CPU_*.xpr` in Vivado 2019.2 using a working copy.
2. Regenerate the clock-wizard and instruction-memory IP products. Do not modify the clock configuration, RTL or VC707 XDC constraints if reproducing Table IV.
3. The default simulation top is a marker-based counter test (A and C) or the configuration-specific interaction suite (C1–C3). Select the dependency test tops in the same simulation fileset to exercise directed hazards.
4. Run synthesis and implementation and inspect setup/hold slack, clocks and hierarchical subsystem utilization. Check the counter signals at the ROI boundary using ILA.
5. To repeat a board workload, load its archived program image through the UART loader (115200 baud, 8N1). The original PC-side UART upload script has not yet been identified in this snapshot; the five RF4 project variants are also not yet included.

Run `python3 tools/verify_rtl_layout.py` for a static project-reference and clock check. The relocated RF1 projects have not yet been opened or rerun in Vivado. For exact provenance, use the manuscript's [commit 92bed9d](https://github.com/ductoan12-afk/RV32I-Branch-Performance-Model/tree/92bed9dba1ac892655942e592ad2d5bafdaa43c6); it retains the original project hierarchy.

| CPU | Documented timing-compliant operating frequency |
|---|---:|
| A | 137 MHz |
| C | 120 MHz |
| C1 | 138 MHz |
| C2 | 125 MHz |
| C3 | 149 MHz |

Use [final RF1 report excerpts](../evidence/paper/) for Table IV. The [placement-directive sensitivity workflow](../fpga_multiseed/) compares eight directives for each CPU using its original constraints. These estimates do not replace the operating points above. The consolidated Tcl wrappers document the console procedure; they have not themselves been rerun in Vivado.

The supplied [SKY130 pre-layout materials](../asic_sky130/) use a separate flow. Their reproduction limitations and the absence of the manuscript's OpenROAD archive are documented in [provenance](PROVENANCE.md).
