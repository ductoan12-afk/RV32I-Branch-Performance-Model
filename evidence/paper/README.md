# Final manuscript evidence

Supporting records for *Exact Differential Cycle Prediction and Control–Data Hazard Coupling for Early Branch Resolution in Five-Stage RV32I Processors*.

| Record | Scope |
|---|---|
| `Embench_FPGA_validation.zip` / `.csv` | 68 saved RF1 ILA target captures; six counters and model/reference comparisons |
| `CoreMark_RF4_validation.zip` / `.csv` | Five saved RF4 ILA captures, ten iterations; both stall metrics compared with archived FPGA and M2 totals |
| `CPU_A/`, `CPU_C/`, `CPU_C1/`, `CPU_C2/`, `CPU_C3/` | Final RF1 numerical excerpts from routed timing summaries and hierarchical resource reports |
| `rf1.csv` | Table 4 values; CPU subsystem resource scope, routed design timing scope |
| `design.sha256` | 130 RF1 synthesizable SystemVerilog, XDC and IP configuration files; CRLF normalized to LF |
| `verify.py` | Independent reading of the captured counter data, report and design hash checks |
| `btfn.py` | Trace-based first-order BTFN analysis |

## Verification

From the repository root run `python3 evidence/paper/verify.py`. The ILA CSV format includes a radix metadata row before numeric samples. The verifier reads the recorded `perf_done` sample (512), verifies the archive and per-capture hashes and compares the six counters. The public report excerpts retain timing, path-delay and subsystem resource metrics; detailed original reports are retained privately.

CPU A baseline and RF1 CoreMark totals are archived in the corresponding experiment result directories. The final Embench target captures supersede the earlier reconstruction table as independent evidence. RF4 captures preserve measured counter results; the RF4 model uses rising-edge write without internal same-cycle WB bypass. The source manifest covers RF1 only. The selected frequencies are the reported timing-compliant implemented operating points, not a proof of a global hardware maximum.

The verifier checks saved records; full FPGA reproduction requires Vivado 2019.2, VC707 and the benchmark loading workflow. To rerun the models and Sodor simulations, follow the main README. For BTFN, use `python3 evidence/paper/btfn.py`; the script reads the compressed Spike traces, counts only conditional branches inside the ROI and uses the fixed-stall first-order model of Section 6.8.
