"""Timing-aware analysis of differential M2 predictions."""

from dataclasses import dataclass
from fractions import Fraction
from typing import Optional
from math import ceil


def positive_frequency(value):

    try:
        f = Fraction(str(value))

    except (ValueError, ZeroDivisionError) as exc:
        raise ValueError("Invalid frequency") from exc

    if f <= 0:
        raise ValueError("Frequency must be positive")

    return f


@dataclass(frozen=True)
class TimingResult:

    baseline_us: Fraction
    break_even_mhz: Fraction

    target_us: Optional[Fraction] = None
    speedup: Optional[Fraction] = None
    stall_limit: Optional[Fraction] = None
    max_integer_delta: Optional[int] = None

    status: str = "UNKNOWN"


# ============================================================
# Timing-aware analysis
# ============================================================

def analyze_timing(na, nx, saved, delta, fa, fx=None):

    if any(
        type(v) is not int
        for v in (na, nx, saved, delta)
    ):
        raise ValueError(
            "Cycle quantities must be integers"
        )

    if na <= 0 or nx <= 0:
        raise ValueError(
            "Cycle counts must be positive"
        )

    if nx != na - saved + delta:
        raise ValueError(
            "Inconsistent cycle decomposition"
        )

    fa = positive_frequency(fa)

    # Baseline execution time (microseconds).
    ta = na / fa

    # Break-even frequency (MHz).
    fbe = fa * Fraction(nx, na)

    # Target frequency is not yet available.
    if fx is None:

        return TimingResult(
            ta,
            fbe
        )

    fx = positive_frequency(fx)

    # Target execution time (microseconds).
    tx = nx / fx

    # Speedup relative to CPU A.
    speedup = ta / tx

    # Strict upper bound on differential stall cost.
    limit = saved - na * (1 - fx / fa)

    # Maximum integer stall difference
    # that satisfies delta < limit.
    max_delta = ceil(limit) - 1

    status = (
        "FASTER" if speedup > 1 else
        "SLOWER" if speedup < 1 else
        "EQUAL"
    )

    return TimingResult(
        ta,
        fbe,
        tx,
        speedup,
        limit,
        max_delta,
        status
    )


# ============================================================
# Command-line interface
# ============================================================

def main():

    import argparse

    from architecture_config import ARCHITECTURES
    from trace_reader import read_trace
    from model_m0 import predict_m0
    from model_m2 import predict_m2

    p = argparse.ArgumentParser(
        description=__doc__
    )

    p.add_argument("trace")

    p.add_argument(
        "--baseline-cycles",
        type=int,
        required=True
    )

    p.add_argument(
        "--freq",
        nargs="+",
        required=True
    )

    p.add_argument(
        "--baseline-config", choices=("A", "A_RF4"), default="A",
        help="Configuration supplying the measured baseline cycles and frequency."
    )
    args = p.parse_args()

    freq = {}

    for item in args.freq:

        try:

            name, value = item.split("=", 1)

            name = name.upper()

            if name not in ARCHITECTURES or name in freq:
                raise ValueError(
                    "Unknown or duplicate CPU"
                )

            freq[name] = positive_frequency(value)

        except ValueError as exc:

            p.error(
                f"Invalid --freq {item}: {exc}"
            )

    if args.baseline_config not in freq:

        p.error(
            f"Supply baseline frequency {args.baseline_config}=MHz"
        )

    trace = read_trace(args.trace)

    na = args.baseline_cycles

    def fmt(value):

        return (
            "-"
            if value is None
            else f"{float(value):.6f}"
        )

    print(
        f"{'CPU':<4} "
        f"{'Cycles':>12} "
        f"{'F_MHz':>12} "
        f"{'Time_us':>16} "
        f"{'Speedup':>12} "
        f"{'F_BE_MHz':>12} "
        f"{'DeltaS':>12} "
        f"{'LimitS':>16} "
        f"{'MaxInt':>12} "
        f"{'Status':<8}"
    )

    print("-" * 125)



    for name in sorted(ARCHITECTURES, key=lambda name: name.removesuffix("_RF4")):

        if name.endswith("_RF4") != args.baseline_config.endswith("_RF4"):
            continue

        m0 = predict_m0(
            trace, na, name, baseline=args.baseline_config
        )

        m2 = predict_m2(
            trace, na, name, baseline=args.baseline_config
        )

        r = analyze_timing(
            na,
            m2.predicted_cycles,
            m0.saved_cycles,
            m2.delta_stalls,
            freq[args.baseline_config],
            freq.get(name)
        )

        print(
            f"{name:<4} "
            f"{m2.predicted_cycles:>12} "
            f"{fmt(freq.get(name)):>12} "
            f"{fmt(r.target_us):>16} "
            f"{fmt(r.speedup):>12} "
            f"{fmt(r.break_even_mhz):>12} "
            f"{m2.delta_stalls:>12} "
            f"{fmt(r.stall_limit):>16} "
            f"{str(r.max_integer_delta) if r.max_integer_delta is not None else '-':>12} "
            f"{r.status:<8}"
        )

if __name__ == "__main__":

    main()
