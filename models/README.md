# Differential prediction models

[Repository home](../README.md) · [Reproduction](../docs/REPRODUCE.md)

| File | Purpose |
|---|---|
| [architecture_config.py](architecture_config.py) | Core-specific branch gaps, operand use and forwarding/readiness |
| [model_m0.py](model_m0.py) | Nominal control-gap saving |
| [model_m1.py](model_m1.py) | Static instruction-distance stall estimation |
| [model_m2.py](model_m2.py) | Dynamic pipeline timing and operand-readiness estimation |
| [model_absolute.py](model_absolute.py) | Absolute timing helpers for independent Sodor validation |
| [rv32i_decoder.py](rv32i_decoder.py), [trace_reader.py](trace_reader.py), [spike_trace_extractor.py](spike_trace_extractor.py) | Instruction decoding, compressed/plain CSV input and Spike log extraction |
| [timing_analysis.py](timing_analysis.py) | Cycle/frequency comparison |
| [tests/](tests/) | Original unit tests and added RF4 baseline/CLI/gzip tests |

Run from the repository root:
```bash
python3 -m unittest discover -s models -p 'test_*.py'
python3 models/model_m2.py traces/spike/embench_1m/aha-mont64.csv.gz --baseline-cycles 1307255
```

The default baseline is CPU A with RF1 effective readiness. RF4 baseline cycle prediction requires an actual RF4 baseline count. See the reproduction guide for `--baseline-config` and historical `--all-configs`.
