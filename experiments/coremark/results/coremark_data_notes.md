# CoreMark evaluation data

The tables cover the ten-iteration CoreMark workload used in Sections VI-B and VI-C (Table II). RF1 is the reference register-file organization. RF1 and RF4 represent effective WB availability of 1 and 0, respectively. RF2 and RF3 are not separately tabulated here.

- `coremark_iter10_results.csv`: Consolidated RF1 experimental and model results, based on the archived CoreMark results table. CPU A is the measured cycle-count reference; target cycle predictions and cycle errors are left blank for A. CPI and estimated execution time are calculated from the reported counters and clock frequencies.
- `coremark_register_file_results.csv`: Consolidated RF1/RF4 stall results for Section VI-B, based on archived experimental confirmations and prediction results from December 2026. The RF4 results are from the December 3 and December 8 research records, with experimental agreement confirmed by the researcher. The RF1 M2 prediction log was checked against the archived table on December 12. Five later RF4 ILA captures are independently checked in [CoreMark_RF4_validation.csv](../../../evidence/paper/CoreMark_RF4_validation.csv); original RF1 captures for every configuration are not available in this snapshot; these tables are consolidated results, not raw instrument exports.

The compressed trace can be restored using `gzip -dk traces/spike/coremark_iter10.csv.gz` from the artifact root before running the prediction scripts. Preserve the original CoreMark license with the source files.
