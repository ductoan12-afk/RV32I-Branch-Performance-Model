# Architectural reference traces

[Repository home](../../README.md) · [Reproduction guide](../../docs/REPRODUCE.md)

These Spike RV32I traces supply the architectural input to the prediction models. The common CSV schema is `index,pc,instr,taken,marker`; ROI markers define the measurement convention. Trace interpretation is implemented by [trace_reader.py](../../models/trace_reader.py) and [spike_trace_extractor.py](../../models/spike_trace_extractor.py).

| Inputs | Files |
|---|---|
| Directed | D1, D2_1, D2_2, D3_1, D3_2 CSVs |
| Synthetic branch | SB01–SB10 CSVs |
| Synthetic dependency | SD01–SD08 CSVs |
| CoreMark | [coremark_iter10.csv.gz](coremark_iter10.csv.gz) |
| Embench-IoT | [17 compressed traces](embench_1m/) |

Keep the original gzip archives and extract copies with `gzip -dk` before running the prediction models. For matching measured baseline cycles and examples, see the [experiment index](../../experiments/README.md).
