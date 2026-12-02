"""Compare a single threshold and an inverting Schmitt trigger offline."""

from argparse import ArgumentParser
from itertools import product
from math import isclose


REFERENCE_V = 1.65
REF_OHM = 10_000
FEEDBACK_OHM = 330_000
OUTPUT_HIGH_V = 3.20
OUTPUT_LOW_V = 0.10

INPUT_V = (
    (1.40, 1.50, 1.58, 1.60, 1.63)
    + (1.625, 1.674) * 6
    + (1.69, 1.72, 1.79, 1.83, 1.75, 1.69)
    + (1.626, 1.674) * 6
    + (1.61, 1.58, 1.55, 1.45)
)


def trip_v(
    reference_v: float,
    output_v: float,
    ref_ohm: float,
    feedback_ohm: float,
    shift_v: float = 0.0,
) -> float:
    """Compute the inverting-input trip point with a lumped input offset."""
    feedback_weight = ref_ohm / (ref_ohm + feedback_ohm)
    return reference_v + feedback_weight * (output_v - reference_v) + shift_v


UPPER_V = trip_v(REFERENCE_V, OUTPUT_HIGH_V, REF_OHM, FEEDBACK_OHM)
LOWER_V = trip_v(REFERENCE_V, OUTPUT_LOW_V, REF_OHM, FEEDBACK_OHM)


def schmitt(samples_v: tuple[float, ...], initial_high: bool) -> tuple[bool, ...]:
    high = initial_high
    results = []
    for voltage in samples_v:
        if high and voltage >= UPPER_V:
            high = False
        elif not high and voltage <= LOWER_V:
            high = True
        results.append(high)
    return tuple(results)


def transition_samples(states: tuple[bool, ...]) -> tuple[int, ...]:
    return tuple(
        index
        for index, (before, after) in enumerate(zip(states, states[1:]), start=1)
        if before != after
    )


def tolerance_corners() -> tuple[tuple[float, float], ...]:
    corners = product(
        (1.635, 1.665),
        (3.10, 3.25),
        (0.05, 0.18),
        (9900, 10100),
        (326700, 333300),
        (-0.005, 0.005),
    )
    trips = []
    for reference, high, low, ref_r, fb_r, offset in corners:
        lower = trip_v(reference, low, ref_r, fb_r, offset)
        upper = trip_v(reference, high, ref_r, fb_r, offset)
        trips.append((lower, upper))
    return tuple(trips)


def loaded_pullup_v() -> float:
    """Output-high voltage with an off open-drain FET in the static example."""
    feedback_path = FEEDBACK_OHM + REF_OHM
    pullup_ohm, load_ohm, pullup_v = 10_000, 100_000, 3.3
    source_current_a = pullup_v / pullup_ohm + REFERENCE_V / feedback_path
    conductance_s = 1 / pullup_ohm + 1 / load_ohm + 1 / feedback_path
    return source_current_a / conductance_s


def verify() -> None:
    for output_v, calculated in ((3.20, UPPER_V), (0.10, LOWER_V)):
        current_from_reference = (1.65 - calculated) / 10_000
        current_from_output = (output_v - calculated) / 330_000
        if not isclose(current_from_reference + current_from_output, 0, abs_tol=1e-16):
            raise AssertionError(calculated)

    if schmitt((UPPER_V, REFERENCE_V, LOWER_V, REFERENCE_V), True) != (
        False, False, True, True
    ):
        raise AssertionError("Exact trip or between-threshold memory failed")
    if schmitt((REFERENCE_V,) * 3, False) != (False,) * 3:
        raise AssertionError("A low state must persist within the window")
    if schmitt((REFERENCE_V,) * 3, True) != (True,) * 3:
        raise AssertionError("A high state must persist within the window")

    one_threshold = tuple(value < REFERENCE_V for value in INPUT_V)
    # The first noise burst crosses 11 times; the second crosses 13 times.
    if len(transition_samples(one_threshold)) != 24:
        raise AssertionError("Expected repeated toggles in the single-threshold example")
    observed = transition_samples(schmitt(INPUT_V, initial_high=True))
    if observed != (18, 36):
        raise AssertionError(observed)

    low, high = zip(*tolerance_corners())
    windows = tuple(upper - lower for lower, upper in zip(low, high))
    expected_min = (3.10 - 0.18) * 9900 / (9900 + 333300)
    expected_max = (3.25 - 0.05) * 10100 / (10100 + 326700)
    if not isclose(min(windows), expected_min) or not isclose(max(windows), expected_max):
        raise AssertionError("Expected resistor-ratio limits for the window")

    high_level = loaded_pullup_v()
    load_residual = (
        (3.3 - high_level) / 10_000
        + (1.65 - high_level) / 340_000
        - high_level / 100_000
    )
    if not isclose(load_residual, 0.0, abs_tol=1e-16):
        raise AssertionError(high_level)
    print("PASS KCL, exact boundaries, state memory, 39-sample trace, tolerance and pull-up")


def main() -> None:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", help="check against known outcomes")
    args = parser.parse_args()

    one_threshold = tuple(value < REFERENCE_V for value in INPUT_V)
    hysteresis = schmitt(INPUT_V, initial_high=True)
    print(f"upper={UPPER_V:.6f} V, lower={LOWER_V:.6f} V")
    print(f"single_threshold_transitions={transition_samples(one_threshold)}")
    print(f"hysteresis_transitions={transition_samples(hysteresis)}")
    lows, highs = zip(*tolerance_corners())
    windows = tuple(upper - lower for lower, upper in zip(lows, highs))
    print(
        f"corners: lower={min(lows):.6f}..{max(lows):.6f} V, "
        f"upper={min(highs):.6f}..{max(highs):.6f} V, "
        f"window={min(windows) * 1000:.1f}..{max(windows) * 1000:.1f} mV"
    )
    print(f"loaded open-drain high={loaded_pullup_v():.6f} V")
    if args.verify:
        verify()


if __name__ == "__main__":
    main()
