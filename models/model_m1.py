"""M1: static-distance differential performance prediction."""

from dataclasses import dataclass

from architecture_config import get_architecture
from model_m0 import measurement_window, predict_m0


@dataclass(frozen=True)
class StallEstimate:

    total: int
    branch: int
    stop: int

    @property
    def cycle_cost(self):
        return self.total + self.stop


# ============================================================
# Independent operand waiting time
# ============================================================

def operand_wait(arch, producer_type, distance, use_stage):

    wait = 0

    while True:

        age = distance + wait

        if (
            arch.operand_ready(
                producer_type, age, use_stage
            )
            and not arch.load_use_guard(
                producer_type, age
            )
        ):
            return wait

        wait += 1


# ============================================================
# Static-distance stall estimation
# ============================================================

def estimate_stalls_m1(trace, target):

    arch = get_architecture(target)

    w = measurement_window(trace)

    latest = {}

    total = branch = stop = 0

    # Include prefix and STOP for ROI mode.
    end = w.stop + int(w.marker_mode)

    for i in range(end):

        d = trace[i].instruction

        if d.requires_special_timing:
            raise ValueError(
                "Special timing outside M1 scope"
            )

        stage = arch.operand_use_stage(d)

        waits = []

        # Find the newest producer for every source operand.
        for r in d.dependency_registers:

            if r in latest:

                j, q = latest[r]

                distance = i - j - 1

                waits.append(
                    operand_wait(
                        arch, q, distance, stage
                    )
                )

        # Independent operand waiting times.
        s = max(waits, default=0)

        # Count stalls belonging to retired ROI instructions.
        if w.start <= i < w.stop:

            total += s

            if d.is_branch:
                branch += s

        # STOP stalls affect ROI duration but not ROI counters.
        elif w.marker_mode and i == w.stop:

            stop = s

        # Update producer AFTER checking source operands.
        if d.writes_register:

            latest[d.rd] = (
                i,
                d.producer_type
            )

    return StallEstimate(
        total,
        branch,
        stop
    )


# ============================================================
# Differential cycle prediction
# ============================================================

@dataclass(frozen=True)
class M1Result:

    cpu: str
    retired: int
    stalls: StallEstimate
    delta_stalls: int
    predicted_cycles: int

    @property
    def predicted_cpi(self):

        return self.predicted_cycles / self.retired


def predict_m1(trace, baseline_cycles, target, *, baseline="A"):

    m0 = predict_m0(
        trace,
        baseline_cycles,
        target,
        baseline=baseline
    )

    sa = estimate_stalls_m1(trace, baseline)

    sx = estimate_stalls_m1(trace, target)

    delta = sx.cycle_cost - sa.cycle_cost

    cycles = m0.predicted_cycles + delta

    if cycles < m0.retired:

        raise ValueError(
            "Prediction below one cycle per instruction"
        )

    return M1Result(
        m0.cpu,
        m0.retired,
        sx,
        delta,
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
        "CPU  Stall BranchS StopS DeltaS Cycles CPI"
    )

    for name in (ARCHITECTURES if args.all_configs else sorted(ARCHITECTURES, key=lambda name: name.removesuffix("_RF4"))):

        if not args.all_configs and name.endswith("_RF4") != args.baseline_config.endswith("_RF4"):
            continue

        r = predict_m1(
            trace,
            args.baseline_cycles,
            name,
            baseline=args.baseline_config
        )

        s = r.stalls

        print(
            f"{r.cpu:4} "
            f"{s.total:5} "
            f"{s.branch:7} "
            f"{s.stop:5} "
            f"{r.delta_stalls:6} "
            f"{r.predicted_cycles:6} "
            f"{r.predicted_cpi:.6f}"
        )
