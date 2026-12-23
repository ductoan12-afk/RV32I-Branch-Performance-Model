"""M0: branch-penalty-only differential prediction."""

from dataclasses import dataclass
from architecture_config import get_architecture


@dataclass(frozen=True)
class MeasurementWindow:
    start: int
    stop: int
    marker_mode: bool

    @property
    def retired(self):
        return self.stop - self.start


def measurement_window(trace):
    """Zero-based ROI bounds: start inclusive, stop exclusive."""

    markers = [
        (i, e.marker)
        for i, e in enumerate(trace)
        if e.marker != "NONE"
    ]

    if not markers:

        w = MeasurementWindow(
            0, len(trace), False
        )

    elif [m for _, m in markers] == ["START", "STOP"]:

        w = MeasurementWindow(
            markers[0][0] + 1,
            markers[1][0],
            True
        )

    else:
        raise ValueError("Invalid START/STOP markers")

    if w.retired <= 0:
        raise ValueError("Measurement window is empty")

    return w


@dataclass(frozen=True)
class M0Result:

    cpu: str
    retired: int
    branches: int
    taken: int
    taken_eff: int
    saved_cycles: int
    predicted_cycles: int

    @property
    def predicted_cpi(self):
        return self.predicted_cycles / self.retired


def predict_m0(trace, baseline_cycles, target, *, baseline="A"):

    a = get_architecture(baseline)
    x = get_architecture(target)

    w = measurement_window(trace)

    if type(baseline_cycles) is not int or baseline_cycles < w.retired:
        raise ValueError("Invalid measured baseline cycle count")

    if a.jump_penalty != x.jump_penalty:
        raise ValueError("M0 assumes equal jump penalties")

    roi = trace[w.start:w.stop]

    branches = sum(
        e.instruction.is_branch for e in roi
    )

    taken = sum(
        e.taken is True for e in roi
    )

    # Effective taken-branch count
    taken_eff = taken

    # Final retirement has no outgoing gap
    # in reset-to-N measurement mode.
    if not w.marker_mode and roi[-1].taken is True:
        taken_eff -= 1

    # M0 assumes zero differential stall cost.
    saved = (
        a.branch_penalty - x.branch_penalty
    ) * taken_eff

    cycles = baseline_cycles - saved

    if cycles < w.retired:
        raise ValueError(
            "Prediction below one cycle per instruction"
        )

    return M0Result(
        x.name,
        w.retired,
        branches,
        taken,
        taken_eff,
        saved,
        cycles
    )


if __name__ == "__main__":

    import argparse

    from trace_reader import read_trace
    from architecture_config import ARCHITECTURES

    p = argparse.ArgumentParser(description=__doc__)

    p.add_argument("trace")

    p.add_argument(
        "--baseline-cycles",
        type=int,
        required=True
    )

    p.add_argument(
        "--baseline-config", choices=("A", "A_RF4"), default="A",
        help="Architecture whose measured cycle count is supplied (default: RF1 CPU A)."
    )

    p.add_argument(
        "--all-configs", action="store_true",
        help="Include RF1 and RF4 against the one supplied baseline (historical ten-configuration mode)."
    )

    args = p.parse_args()

    trace = read_trace(args.trace)

    print(
        "CPU  Retired Branches Taken "
        "TakenEff Saved Cycles CPI"
    )

    for name in (ARCHITECTURES if args.all_configs else sorted(ARCHITECTURES, key=lambda name: name.removesuffix("_RF4"))):

        if not args.all_configs and name.endswith("_RF4") != args.baseline_config.endswith("_RF4"):
            continue

        r = predict_m0(
            trace,
            args.baseline_cycles,
            name,
            baseline=args.baseline_config
        )

        print(
            f"{r.cpu:4} "
            f"{r.retired:7} "
            f"{r.branches:8} "
            f"{r.taken:5} "
            f"{r.taken_eff:8} "
            f"{r.saved_cycles:5} "
            f"{r.predicted_cycles:6} "
            f"{r.predicted_cpi:.6f}"
        )
