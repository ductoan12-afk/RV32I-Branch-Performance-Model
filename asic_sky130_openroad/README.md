# Supplementary material

Cycle–Frequency Tradeoff of Early Branch Resolution in Five-Stage RV32I Processors: Exact Differential Prediction on FPGA and SKY130

RTL, Spike traces, models, unit tests, Sodor results and FPGA counter captures are in the public repository cited in the paper (commit 92bed9d). This archive holds the data behind the placement-directive study and the SKY130 implementation.

## fpga_multiseed/ (Section VI, Timing, Resources and Execution Time)

- `run_multiseed.tcl`: Vivado script that places and routes each RF1 design with eight placement directives at its original clock target.
- `fpga_multiseed_runs.csv`: one row per core and directive. Columns: period, WNS, WHS, fmax = 1/(T − WNS), LUT and FF counts, and CoreMark speedup over A under the same directive (board-measured cycle counts).
- `fpga_multiseed_summary.csv`: median and range per core.
- `fpga_multiseed_table.tex`: the per-directive table referred to in the paper.

## sky130/ (Section V, ASIC Implementation, and Section VI, ASIC Implementation)

- `scripts/flow_sram.py`: Yosys synthesis and OpenROAD flow (floorplan, placement, CTS, repair, global routing) with SRAM interface constraints.
- `scripts/flow_gl.py`: writes the post-global-route netlist used for power.
- `scripts/sim/`, `scripts/cov2act.py`, `scripts/power_tcl.tmpl`, `scripts/run_power.sh`: Verilator gate-level CoreMark simulation, conversion of toggle counts to net activities, and OpenROAD power analysis at 100 MHz.
- `results/openroad_sram_runs_v2.csv`: all 45 runs (5 cores × 3 SRAM models × 3 clock targets).
- `results/openroad_sram_table_v3.csv`: medians and ranges, power and CoreMark energy (SKY130 table in Section VI).
- `runs/<SRAM>_P<period>/<core>/`: wrapper RTL, synthesis script, synthesized netlist, OpenROAD script, log and summary of each run. SRAM models: `OR` = OpenRAM 2 KB macro timing, `R15` and `R30` = 1.5 ns and 3.0 ns access. `P8`, `P9`, `P10` = clock targets in ns.
- `power/<core>/`: post-global-route netlist and power reports (nominal activities and data activities scaled to 1%).

Tools: Yosys 0.38, OpenROAD 2.0, SkyWater SKY130 HD library (typical corner, 25 °C, 1.8 V), platform files from OpenROAD-flow-scripts, Verilator 5.
