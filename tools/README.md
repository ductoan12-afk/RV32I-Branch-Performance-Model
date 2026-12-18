# Verification tools

[Repository home](../README.md) · [Reproduction guide](../docs/REPRODUCE.md)

Run `python3 tools/verify_artifact.py` from the repository root with Python 3.10+. It invokes the original model and evidence checks, validates supplementary file checksums and regenerates placement-derived tables in a temporary directory.

The verifier performs archive and model-unit-test validation, not hardware remeasurement or full RTL simulation. Original archived result files are not overwritten.
