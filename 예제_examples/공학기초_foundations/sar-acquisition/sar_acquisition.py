"""Compare acquisition time, discarded samples and input impedance offline."""

from argparse import ArgumentParser
from dataclasses import dataclass
from math import exp, isclose, log


BITS = 12
SPAN_V = 4.096
LSB_V = SPAN_V / (1 << BITS)
HALF_LSB_V = LSB_V / 2
CAPACITANCE_F = 25e-12
SWITCH_OHMS = 1_000
CONVERSION_US = 1.20
INPUT_V = {"A": 0.20025, "B": 3.90025}


@dataclass(frozen=True)
class Strategy:
    acquisition_us: float
    source_ohms: float
    samples_per_visit: int = 1

    @property
    def tau_us(self) -> float:
        return (self.source_ohms + SWITCH_OHMS) * CAPACITANCE_F * 1e6

    @property
    def per_channel_sps(self) -> float:
        slot_us = self.acquisition_us + CONVERSION_US
        return 1e6 / (len(INPUT_V) * self.samples_per_visit * slot_us)


STRATEGIES = {
    "short": Strategy(1.80, 12_000),
    "longer_acquisition": Strategy(3.30, 12_000),
    "discard_first": Strategy(1.80, 12_000, samples_per_visit=2),
    "lower_impedance": Strategy(1.80, 4_700),
}


@dataclass(frozen=True)
class Reading:
    channel: str
    index_in_visit: int
    keep: bool
    held_v: float

    @property
    def error_v(self) -> float:
        return self.held_v - INPUT_V[self.channel]

    @property
    def code(self) -> int:
        return min((1 << BITS) - 1, max(0, int(self.held_v / LSB_V)))


def acquire(held_v: float, input_v: float, acquisition_us: float, tau_us: float) -> float:
    """Update a one-pole held voltage. The state is retained during conversion."""
    return input_v + (held_v - input_v) * exp(-acquisition_us / tau_us)


def scan(strategy: Strategy, sequence: str = "BABA") -> tuple[Reading, ...]:
    held_v = INPUT_V["A"]  # Assume A was settled before the scan starts.
    readings = []
    for channel in sequence:
        input_v = INPUT_V[channel]
        for index in range(1, strategy.samples_per_visit + 1):
            held_v = acquire(held_v, input_v, strategy.acquisition_us, strategy.tau_us)
            readings.append(
                Reading(channel, index, index == strategy.samples_per_visit, held_v)
            )
    return tuple(readings)


def verify() -> None:
    # For a half-life, a fixed 4 V step must retain exactly 2 V of error.
    half_life = 0.325 * log(2)
    if not isclose(acquire(0.0, 4.0, half_life, 0.325), 2.0, abs_tol=1e-12):
        raise AssertionError("One-pole half-life expectation failed")

    # At the derived full-scale bound the residual is one half LSB.
    bound_us = 0.325 * 13 * log(2)
    at_bound = acquire(0.0, SPAN_V, bound_us, 0.325)
    before_bound = acquire(0.0, SPAN_V, bound_us - 0.001, 0.325)
    if not isclose(SPAN_V - at_bound, 0.0005, abs_tol=1e-12):
        raise AssertionError("Full-scale half-LSB expectation failed")
    if SPAN_V - before_bound <= 0.0005:
        raise AssertionError("Shorter full-scale acquisition must exceed half an LSB")

    expected_within_limit = {
        "short": False,
        "longer_acquisition": True,
        "discard_first": True,
        "lower_impedance": True,
    }
    for name, strategy in STRATEGIES.items():
        kept = tuple(reading for reading in scan(strategy) if reading.keep)
        worst = max(abs(reading.error_v) for reading in kept)
        if (worst <= 0.0005) != expected_within_limit[name]:
            raise AssertionError((name, worst))

    short_scan = scan(STRATEGIES["short"])
    if [reading.code for reading in short_scan[:2]] != [3885, 214]:
        raise AssertionError("Expected opposing code shifts after A-to-B and B-to-A")
    stationary = scan(STRATEGIES["short"], sequence="AAAA")
    if any(reading.error_v != 0 for reading in stationary):
        raise AssertionError("A settled constant input should remain unchanged")

    discard = scan(STRATEGIES["discard_first"], sequence="B")
    if discard[0].keep or not discard[1].keep:
        raise AssertionError("Expected one discarded and one delivered result")
    error_two_slots_v = 3.7 * exp(-3.6 / 0.325)
    if not isclose(abs(discard[1].error_v), error_two_slots_v, abs_tol=1e-12):
        raise AssertionError("Two independent windows must match the total open time")
    if not isclose(STRATEGIES["discard_first"].per_channel_sps, 1e6 / 12):
        raise AssertionError("Discarded conversions must still use a slot")
    print("PASS four strategies, half-life, full-scale bound, channel history, and slot accounting")


def main() -> None:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", help="check expected results")
    args = parser.parse_args()
    print(f"half LSB: {HALF_LSB_V * 1e3:.3f} mV")
    for name, strategy in STRATEGIES.items():
        kept = tuple(reading for reading in scan(strategy) if reading.keep)
        errors = ", ".join(
            f"{r.channel}={r.error_v * 1e3:+.3f} mV (code {r.code})" for r in kept
        )
        print(f"{name}: {strategy.per_channel_sps / 1000:.3f} kS/s/channel; {errors}")
    if args.verify:
        verify()


if __name__ == "__main__":
    main()
