"""M2: dynamic pipeline-timing differential prediction."""

from dataclasses import dataclass

from architecture_config import get_architecture
from model_m0 import measurement_window, predict_m0


@dataclass(frozen=True)
class PipelineEvent:

    index: int
    id_cycle: int
    stalls: int
    ex_cycle: int
    gap: int


@dataclass(frozen=True)
class StallEstimate:

    total: int
    branch: int
    stop: int

    @property
    def cycle_cost(self):
        return self.total + self.stop


# ============================================================
# Dynamic pipeline timing
# ============================================================

def simulate_m2(trace, target):

    arch = get_architecture(target)

    w = measurement_window(trace)

    latest = {}

    # Relative pipeline timeline:
    # First instruction enters ID at cycle 2.
    c = 2

    # Include STOP instruction in marker mode.
    end = w.stop + int(w.marker_mode)

    for i in range(end):

        entry = trace[i]
        d = entry.instruction

        stage = arch.operand_use_stage(d)

        gap = arch.control_gap(d, entry.taken)

        # Find the newest producer of every source operand.
        producers = [
            latest[r]
            for r in d.dependency_registers
            if r in latest
        ]

        # All source operands must be ready
        # in the SAME cycle.
        for s in range(4):

            if all(
                arch.operand_ready(
                    q, c + s - e_j, stage
                )
                and not arch.load_use_guard(
                    q, c + s - e_j
                )
                for e_j, q in producers
            ):
                break

        else:

            raise RuntimeError(
                "Operand readiness did not converge"
            )

        # Consumer enters EX after ID and stalls.
        e = c + s + 1

        # Update newest writer only AFTER
        # resolving the source operands.
        if d.writes_register:

            latest[d.rd] = (
                e,
                d.producer_type
            )

        yield PipelineEvent(
            entry.index,
            c,
            s,
            e,
            gap
        )

        # Update next instruction arrival time.
        c = e + gap


# ============================================================
# Dynamic stall estimation
# ============================================================

def estimate_stalls_m2(trace, target):

    w = measurement_window(trace)

    total = branch = stop = 0

    for i, event in enumerate(
        simulate_m2(trace, target)
    ):

        if w.start <= i < w.stop:

            total += event.stalls

            if trace[i].instruction.is_branch:

                branch += event.stalls

        elif w.marker_mode and i == w.stop:

            stop = event.stalls

    return StallEstimate(
        total,
        branch,
        stop
    )


# ============================================================
# Differential cycle prediction
# ============================================================

@dataclass(frozen=True)
class M2Result:

    cpu: str
    retired: int
    stalls: StallEstimate
    delta_stalls: int
    predicted_cycles: int

    @property
    def predicted_cpi(self):

        return self.predicted_cycles / self.retired


def predict_m2(trace, baseline_cycles, target, *, baseline="A"):

    m0 = predict_m0(
        trace,
        baseline_cycles,
        target,
        baseline=baseline
    )

    sa = estimate_stalls_m2(trace, baseline)

    sx = estimate_stalls_m2(trace, target)

    delta = sx.cycle_cost - sa.cycle_cost

    cycles = m0.predicted_cycles + delta

    if cycles < m0.retired:

        raise ValueError(
            "Prediction below one cycle per instruction"
        )

    return M2Result(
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
        "--detail",
        choices=tuple(ARCHITECTURES)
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

        r = predict_m2(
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

    if args.detail:

        print(
            f"\nDynamic timeline: {args.detail}"
        )

        print(
            "Index Instr  ID Stall EX WB GapAfter"
        )

        for entry, ev in zip(
            trace,
            simulate_m2(trace, args.detail)
        ):

            print(
                f"{ev.index:5} "
                f"{entry.instruction.mnemonic:6} "
                f"{ev.id_cycle:3} "
                f"{ev.stalls:5} "
                f"{ev.ex_cycle:3} "
                f"{ev.ex_cycle + 2:3} "
                f"{ev.gap:8}"
            )
