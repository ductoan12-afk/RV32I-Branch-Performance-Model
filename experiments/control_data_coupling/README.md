# Control–data hazard coupling

[Experiment index](../README.md) · [Results map](../../docs/RESULTS.md)

This model-based experiment varies the nominal branch gap (one, two or three cycles) and register-file availability in C2. The identified coupled case adds 148,143 holds over 17 Embench workloads when the gap changes from two to one cycles and internal WB bypass is absent. This offsets 6.17% of the nominal aggregate saving.

- [Directed example](directed.csv) and [log](directed.log).
- [Pattern validation (17 workloads)](pattern_validation.log).
- [Full sensitivity log](../embench_1m/results/coupling/sensitivity.log).
- [Sensitivity script](../../analyze_control_data_coupling.py) and [pattern verifier](../../verify_coupling_pattern.py).

These are trace-replay estimates, not measurements on a one-cycle-gap FPGA implementation. Inspect the scripts' `--help` output for their arguments.
