# Register-file variants

[Repository home](../../README.md) · [Reproduction guide](../../docs/REPRODUCE.md)

The five checked-in FPGA projects contain the original RF1 register-file implementation. For the RF4 CoreMark experiment, the author supplied the [RF4 Register_file.sv](RF4/Register_file.sv) and confirmed that only this module was replaced in each of CPU A, C, C1, C2 and C3; the other RTL modules remained unchanged relative to RF1.

| Property | RF1 | RF4 |
|---|---|---|
| Register count / data width | 32 / 32 bits | 32 / 32 bits |
| Write edge | Rising | Rising |
| Read ports | Asynchronous | Asynchronous |
| Internal WB bypass | Enabled | Disabled |
| Effective same-cycle WB availability (rho) | 1 | 0 |

Independent external forwarding paths, where present in each processor architecture, are not removed by replacing the register file.

## Recreate an RF4 project

1. Make a separate working copy of the desired RF1 CPU directory from [rtl/fpga](../fpga/).
2. Replace only its `rtl/Register_file.sv` with the supplied RF4 file. Do not add both versions to the same Vivado project: they declare the same module name.
3. Open the copied Vivado project, regenerate the IP products if required, and rebuild. Run the CoreMark ten-iteration workload using the original measurement convention. Verify the selected clock, setup/hold slack and both stall counters before comparing results.

Example (from the repository root, Bash, destination must not already exist):

```bash
test ! -e /tmp/CPU_A_RF4 &&
    cp -R rtl/fpga/CPU_A /tmp/CPU_A_RF4 &&
    cp rtl/register_file_variants/RF4/Register_file.sv /tmp/CPU_A_RF4/rtl/Register_file.sv
```

Use another CPU directory for C, C1, C2 or C3. The same RF4 module applies to all five.

## Evidence and limitations

- [CoreMark RF1/RF4 stall table](../../experiments/coremark/results/coremark_register_file_results.csv).
- [RF4 ILA validation](../../evidence/paper/CoreMark_RF4_validation.csv) and [original capture archive](../../evidence/paper/CoreMark_RF4_validation.zip).
- The author confirmed the module and the single-module substitution. Source comments and whitespace were normalized; the supplied functional statements are unchanged. The original RF1 source manifest is unchanged.
- This is an author-confirmed source recovery, not a contemporaneous RF4 project checksum or an independently archived bitstream. The original RF4 project metadata and complete project snapshot are not present. No new Vivado implementation or RF4 board measurement has been performed as part of this packaging step. Do not infer RF4 operating frequencies from RF1 timing reports.
