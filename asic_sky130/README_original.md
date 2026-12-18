# SKY130 synthesis cross-check (supplementary)

- Library: sky130_fd_sc_hd__tt_025C_1v80.lib (OpenROAD-flow-scripts, commit 1ee90fe7a1193170f59c69f67efd7c32da777b1f).
- Tool: Yosys 0.72 (yowasp-yosys 0.72.0.0.post1310) with ABC.
- RTL: rtl/fpga/CPU_* of repository commit 92bed9d; memories, clock wizard, UART and loader black-boxed (stubs.v, read with -lib).
- Recipes: R1 default ABC liberty script; R2 'strash;map'; R3 'strash;dch,-f;map;topo;upsize;dnsize'; R4 'strash;dch,-f;map;topo;buffer,-p;upsize;dnsize' (synth_R4_*.ys).
  Cells excluded: *lpflow*, *probe*, *clkbuf*, *_0.
- Timing: sta_sky130.py (NLDM tables, pin cap + 1 fF per sink, 0.1 ns start transition, setup_rising at flip-flops; memory outputs ideal). Pre-layout, no placement or clock tree.
- Results: asic_sky130_recipes.csv, asic_sky130_breakeven.csv (CoreMark cycles from Table II).
