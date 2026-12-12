# Directed dependency workloads — dataset notes

This dataset contains the consolidated FPGA measurement and model prediction results for D1, D2.1, D2.2, D3.1 and D3.2 (30 November 2026), supporting Section 6.1.2 and Table 6 of the manuscript. Values are taken from the experimental summaries for D1, D2 and D3; this table is not a raw FPGA counter export. Original counter dumps have not been independently checked for this compilation. The D1 baseline counters and model outputs were retained in the experimental records; other measurement values are based on the confirmed experimental summaries.

- All cycle and stall counts are expressed in clock cycles; `retired` counts retired instructions within the ROI.
- CPU A is the measured reference. Prediction and error fields are intentionally empty for this configuration.
- Signed cycle error = predicted cycle count minus FPGA cycle count.
- Four D1 target branch-stall fields are empty because separate measurements of those counters were not documented in the available summaries. No estimated values are substituted for missing measurements.
- Prediction accuracy is calculated across 20 target cases, excluding the five reference cases.
