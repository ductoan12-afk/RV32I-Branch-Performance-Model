"""Absolute cycle prediction using the M2 dynamic timeline."""

from dataclasses import dataclass

from architecture_config import get_architecture
from model_m0 import measurement_window
from model_m2 import simulate_m2, StallEstimate


@dataclass(frozen=True)
class AbsoluteResult:

    cpu: str
    retired: int
    startup: int
    stalls: StallEstimate
    control_cycles: int
    predicted_cycles: int

    @property
    def predicted_cpi(self):

        return self.predicted_cycles / self.retired


# ============================================================
# Absolute cycle prediction
# ============================================================

def predict_absolute(trace, target, startup_overhead=None):

    arch = get_architecture(target)

    w = measurement_window(trace)

    # Determine measurement boundary overhead.
    if w.marker_mode:

        if startup_overhead is not None:

            raise ValueError(
                "Do not supply startup overhead in ROI mode"
            )

        b = 0

    else:

        b = (
            arch.startup_overhead
            if startup_overhead is None
            else startup_overhead
        )

        if type(b) is not int or b < 0:

            raise ValueError(
                "Reset mode requires known startup overhead"
            )

    total = branch = stop = control = 0

    previous_gap = 0

    start_wb = end_wb = None

    # Obtain dynamic events from M2.
    for i, ev in enumerate(simulate_m2(trace, target)):

        wb = ev.ex_cycle + 2

        # START marker retirement cycle.
        if w.marker_mode and i == w.start - 1:

            start_wb = wb

        # Instructions inside the measurement window.
        if w.start <= i < w.stop:

            total += ev.stalls

            if trace[i].instruction.is_branch:

                branch += ev.stalls

            control += previous_gap

            end_wb = wb

        # STOP instruction contributes to duration,
        # but is excluded from retired ROI counters.
        elif w.marker_mode and i == w.stop:

            stop = ev.stalls

            control += previous_gap

            end_wb = wb

        previous_gap = ev.gap

    stalls = StallEstimate(
        total,
        branch,
        stop
    )

    cycles = (
        w.retired
        + b
        + stalls.cycle_cost
        + control
    )

    # Check consistency with M2's relative WB timeline.
    if w.marker_mode:

        timeline_cycles = (
            end_wb - start_wb - 1
        )

    else:

        timeline_cycles = (
            end_wb + b - 4
        )

    if cycles != timeline_cycles:

        raise RuntimeError(
            "Cycle decomposition mismatch"
        )

    return AbsoluteResult(
        arch.name,
        w.retired,
        b,
        stalls,
        control,
        cycles
    )


# ============================================================
# Command-line interface
# ============================================================

if __name__ == "__main__":

    import argparse

    from trace_reader import read_trace
    from architecture_config import ARCHITECTURES

    p = argparse.ArgumentParser(description=__doc__)

    p.add_argument("trace")

    p.add_argument(
        "--startup-overhead",
        type=int
    )

    args = p.parse_args()

    trace = read_trace(args.trace)

    print(
        "CPU  Retired B Stall BranchS "
        "StopS Control Cycles CPI"
    )

    for name in ARCHITECTURES:

        r = predict_absolute(
            trace,
            name,
            args.startup_overhead
        )

        s = r.stalls

        print(
            f"{r.cpu:4} "
            f"{r.retired:7} "
            f"{r.startup:1} "
            f"{s.total:5} "
            f"{s.branch:7} "
            f"{s.stop:5} "
            f"{r.control_cycles:7} "
            f"{r.predicted_cycles:6} "
            f"{r.predicted_cpi:.6f}"
        )
