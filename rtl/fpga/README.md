# FPGA RTL and implementation projects

[Repository home](../../README.md) · [Reproduction guide](../../docs/REPRODUCE.md) · [Provenance](../../docs/PROVENANCE.md)

Five independent RF1 designs for the Xilinx VC707 (`xc7vx485tffg1761-2`), Vivado 2019.2. All use rising-edge register-file writes with internal WB bypass. Conditional branches differ only in resolution stage and available ID forwarding; JAL/JALR remain in EX.

| CPU | Conditional branch | ID forwarding | Taken gap | Clock (MHz) | RTL | Testbenches | Vivado |
|---|---|---|---:|---:|---|---|---|
| A | EX | — | 3 | 137 | [RTL](CPU_A/rtl/) | [Tests](CPU_A/sim/) | [CPU_A.xpr](CPU_A/CPU_A.xpr) |
| C | ID | EX, MEM, WB | 2 | 120 | [RTL](CPU_C/rtl/) | [Tests](CPU_C/sim/) | [CPU_C.xpr](CPU_C/CPU_C.xpr) |
| C1 | ID | MEM, WB | 2 | 138 | [RTL](CPU_C1/rtl/) | [Tests](CPU_C1/sim/) | [CPU_C1.xpr](CPU_C1/CPU_C1.xpr) |
| C2 | ID | EX, WB | 2 | 125 | [RTL](CPU_C2/rtl/) | [Tests](CPU_C2/sim/) | [CPU_C2.xpr](CPU_C2/CPU_C2.xpr) |
| C3 | ID | WB | 2 | 149 | [RTL](CPU_C3/rtl/) | [Tests](CPU_C3/sim/) | [CPU_C3.xpr](CPU_C3/CPU_C3.xpr) |

## Directory layout

Every CPU has the same structure:

```text
CPU_A/
├── CPU_A.xpr      # Vivado project
├── rtl/           # Processor, memories, FPGA interface and counters
├── sim/           # Dependency, interaction and counter tests
├── constraints/   # VC707 pin/clock constraints and ILA instrumentation
├── ip/            # Clock wizard and instruction BRAM configurations
└── memory_init/   # alu_ref.hex, read by Data_memory_fpga.sv
```

The instruction BRAM does not use a COE initialization file. Research workloads are loaded through the UART loader; their program images and results are in [experiments/](../../experiments/). The retained `alu_ref.hex` initializes the data memory via `$readmemh` and is part of the original design's behavior.

## Review and reproduction

- Start with `riscv_pipelined.sv`, `Hazard_Unit.sv`, `Register_file.sv` and `Controller.sv` in each CPU's RTL directory. The board wrapper is `rv32i_top_mmio_demo_vc707.sv`; the ROI counters are in `rv32i_top_mmio_demo.sv`.
- A and C include separate RS1/RS2 dependency tests and marker-based stall-counter tests. C1, C2 and C3 include their own dependency and interaction suites.
- Open each CPU's `.xpr` in a working copy, regenerate IP output products, and rerun synthesis/implementation; use the [reproduction guide](../../docs/REPRODUCE.md).
- Run `python3 tools/verify_rtl_layout.py` from the repository root for static checks of project references, source coverage, device, simulation top and clock configuration. Run `python3 tools/verify_artifact.py` for the archive verification.

The [130-file RF1 manifest](../../evidence/paper/design.sha256) retains the original SHA-256 values (115 SystemVerilog files, five XDCs and ten XCIs). The retained design/configuration files are byte-identical to the manuscript revision. Project metadata and paths have been reorganized; the original project hierarchy is documented in [provenance](../../docs/PROVENANCE.md). A fresh Vivado 2019.2 rerun is required to verify reproduction from this layout.

[Final RF1 timing evidence](../../evidence/paper/) · [Placement sensitivity](../../fpga_multiseed/) · [RF4 captures](../../evidence/paper/CoreMark_RF4_validation.csv) · [RF4 register-file RTL and substitution guide](../register_file_variants/) (original complete RF4 projects are not included).
