# Supplementary SKY130 pre-layout synthesis and timing archive

This directory preserves the supplied **pre-layout** SKY130 synthesis cross-check, separate from the FPGA results and from the newer OpenROAD physical-design experiment in the manuscript. This preliminary flow does not use the later study's SRAM-interface timing constraints. It is not the evidence for the manuscript's SKY130 global-routing table (Section VI-H, Table 5 in the 28 December 2026 IEEE Access draft). The later study comprises 45 runs (five cores × three SRAM models × three clock targets) and includes area, power and energy estimates. Its original OpenROAD scripts, netlists and reports are designated as separate supplementary material and are not included here. A different core ranking in this preliminary archive is not a contradiction of the later constrained physical-design results.

## Recorded synthesis configuration

The following configuration is transcribed from the contributor's original synthesis notes. See the reproduction limitations below for discrepancies between the described R4 recipe and the supplied scripts.

- Library: `sky130_fd_sc_hd__tt_025C_1v80.lib` (OpenROAD-flow-scripts, commit 1ee90fe7a1193170f59c69f67efd7c32da777b1f).
- Tool: Yosys 0.72 (yowasp-yosys 0.72.0.0.post1310) with ABC.
- RTL: `rtl/fpga/CPU_*` of repository commit 92bed9d; memories, clock wizard, UART and loader black-boxed (`stubs.v`, read with `-lib`).
- Recipes: R1 default ABC liberty script; R2 `strash;map`; R3 `strash;dch,-f;map;topo;upsize;dnsize`; R4 `strash;dch,-f;map;topo;buffer,-p;upsize;dnsize` (`synth_R4_*.ys`).
  Cells excluded: `*lpflow*`, `*probe*`, `*clkbuf*`, `*_0`.
- Timing: `sta_sky130.py` (NLDM tables, pin cap + 1 fF per sink, 0.1 ns start transition, `setup_rising` at flip-flops; memory outputs ideal). Pre-layout, no placement or clock tree.
- Results: `asic_sky130_recipes.csv`, `asic_sky130_breakeven.csv` (CoreMark cycles from Table II).

## Files and provenance

- [asic_sky130_recipes.csv](asic_sky130_recipes.csv), [asic_sky130_breakeven.csv](asic_sky130_breakeven.csv), [asic_sky130_sweep.csv](asic_sky130_sweep.csv): original supplied tables.
- `synth_R4_*.ys`: supplied Yosys scripts; `stubs.v` and `sta_sky130.py`: supplied black-box definitions and timing estimator.
- [netlists/](netlists/): five original JSON netlists compressed individually with gzip (lossless); decompress using `gzip -dk netlists/*.json.gz`. The JSON creator identifies Yosys 0.72. [netlists/SHA256SUMS.uncompressed](netlists/SHA256SUMS.uncompressed) records hashes of the original uncompressed bytes.

## Reproduction limitations

The supplied Yosys scripts have machine-specific absolute paths. Although named R4, their ABC command uses `-fast` and their statistics output is named `stat_R5_fast.txt`; the contributor description names a different R4 ABC script. The correspondence of scripts to the archived R4 netlists/CSV recipe labels therefore requires confirmation. The original files are retained rather than silently changing them. The matching Liberty file and full original synthesis logs are not included.

The `time_us` column in the break-even CSV is retained as supplied. Its numerical values are consistent with milliseconds (cycles divided by MHz and then by 1,000), not microseconds. Do not use the column label as a unit without correction. The delay values in the supplied sweep repeat across the five settings for each CPU; no additional independent run is implied by repeated values.

The pre-layout timing estimator excludes physical placement, routed parasitics and clock-tree synthesis. These results should not be described as post-route ASIC timing or verified silicon frequency. A complete, independently identified OpenROAD archive is needed to substantiate the later physical-design comparison.
