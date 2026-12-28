# Verification tools

[Repository home](../README.md) · [Reproduction guide](../docs/REPRODUCE.md)

Run `python3 tools/verify_artifact.py` from the repository root with Python 3.10+. It invokes the model unit tests, project checks, archive evidence checks, small-trace replays and manuscript arithmetic, validates supplementary file checksums, regenerates placement-derived tables in a temporary directory, and checks the SKY130 global-routing records against their logs and summary table.

The verifier performs archive and model-unit-test validation, not hardware remeasurement or full RTL simulation. Original archived result files are not overwritten.

`python3 tools/replay_models.py --benchmark aha-mont64` replays all three models for a full archived benchmark and checks the saved predictions. Omit the benchmark argument to replay all 17 Embench workloads, or select `--coremark`.

[UART loading](../docs/REPRODUCE.md#uart-program-loading): `uart_load.py` sends a validated HEX/BIN image with the shared FPGA loader protocol, and supports an offline dry run and optional Embench UART result log.
