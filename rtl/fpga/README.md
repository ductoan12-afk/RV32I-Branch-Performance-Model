# FPGA RTL and implementation projects

[Repository home](../../README.md) · [Reproduction guide](../../docs/REPRODUCE.md)

Five RF1 project snapshots target the Xilinx VC707, part `xc7vx485tffg1761-2`, using Vivado 2019.2. The processor top-level wrapper, RTL, memory initialization files and IP configurations are preserved at their original paths.

| CPU | ID forwarding | Vivado project | Reported operating clock |
|---|---|---|---:|
| A (EX) | — | [CPU A](CPU_A/Project_lab4_FBGA_dt.xpr) | 137 MHz |
| C (ID) | EX, MEM, WB | [CPU C](CPU_C/project_lab4_FPGA_CPU_C.xpr) | 120 MHz |
| C1 (ID) | MEM, WB | [CPU C1](CPU_C1/project_lab4_FPGA_CPU_C1.xpr) | 138 MHz |
| C2 (ID) | EX, WB | [CPU C2](CPU_C2/project_lab4_FPGA_CPU_C2.xpr) | 125 MHz |
| C3 (ID) | WB | [CPU C3](CPU_C3/project_lab4_FPGA_CPU_C4.xpr) | 149 MHz |

The C3 project retains its original filename containing CPU_C4; the configuration is C3. Recreate IP products in Vivado using a working copy. The [130-file source manifest](../../evidence/paper/design.sha256) identifies the final RF1 design sources and configurations. The [final timing evidence](../../evidence/paper/) and [placement sensitivity](../../fpga_multiseed/) are separate from the project snapshots. RF4 captures are available separately; this archive does not contain a distinct RF4 project snapshot.
