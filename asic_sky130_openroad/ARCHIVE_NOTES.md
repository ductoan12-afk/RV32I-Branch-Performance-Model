# SKY130 global-routing archive

[Repository home](../README.md) · [Results map](../docs/RESULTS.md) · [Supplied README](README.md)

This is the manuscript's constrained SKY130 experiment (Section VI-H, Table V in the 28 December 2026 draft), not the [preliminary Yosys/ABC study](../asic_sky130/). The 45 runs cover five processor variants, three SRAM-interface timing models and three target periods. The baseline CPU A has a median slack-derived frequency of 124.6883 MHz.

## Evidence

| File or directory | Contents |
|---|---|
| [Summary CSV](results/openroad_sram_table_v3.csv) | Per-core frequency and CoreMark speedup statistics, nominal and reduced-data-activity power, and energy |
| [Run-level CSV](results/openroad_sram_runs_v2.csv) | 45 core/SRAM/period combinations |
| [runs/](runs/) | Per-run wrapper RTL, synthesis script and statistics, netlist, OpenROAD Tcl, log and summary |
| [power/](power/) | Five cores' post-global-route netlists, activities and nominal/reduced-activity power reports |
| [scripts/](scripts/) | Supplied synthesis, global-routing and gate-level activity workflow |

SRAM interface models: OR (OpenRAM 2 KB timing: output delay T/2 + 0.41 ns, setup 0.103 ns), R15 (1.5 ns access, 0.3 ns setup) and R30 (3.0 ns access, 0.3 ns setup); clock targets 8, 9 and 10 ns. The flow uses interface delays, not embedded physical SRAM layout.

## Provenance and integrity

The 369 files under the supplied `Access_supplementary/sky130/` directory were imported without byte changes. The original outer `Access_supplementary/README.md` is preserved verbatim as [README.md](README.md); its original paths refer to the ZIP layout. Its FPGA-placement section is covered separately by the repository's [FPGA placement archive](../fpga_multiseed/). No older 118 MHz baseline archive was substituted.

Source archive: `Access_supplementary.zip`  
SHA-256: `642d0dc64b3dfde7776922078fb01e3e3f3dd81b2e0b11d412eb9419c1c45fbc`

The [repository checksum manifest](../supplementary_evidence.sha256) covers the imported files and archive verification tools. Run the following from the repository root (Python 3.10+, standard library only):

```bash
python3 asic_sky130_openroad/verify.py
python3 tools/verify_artifact.py
```

## Scope and fresh reruns

The supplied README identifies Yosys 0.38, OpenROAD 2.0, SKY130 HD typical corner (25 °C, 1.8 V), OpenROAD-flow-scripts platform files and Verilator 5. Original machine-specific paths are preserved in the scripts and logs; adapt them in a separate working copy and obtain the referenced external library/platform files before a fresh rerun. The original toolchain is not bundled. Archive validation is not a fresh implementation, detailed-routing sign-off or measured silicon frequency. Fmax is inferred from setup slack; matched-run CoreMark speedups use archived cycle counts. Synthesized cell area comes from synthesis statistics, not the larger physical-design area after placement/repair. Nominal and 1%-data-activity power use the gate-level activity analysis at 100 MHz, distinct from the generic per-run power estimates in the timing reports. The archive includes power reports and net activity scripts, not every intermediate simulation/physical-design product.
