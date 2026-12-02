"""Single-pole estimate of burst loading at a SAR ADC reference pin."""

import argparse
import csv
from dataclasses import dataclass
from math import exp, expm1, floor, isfinite
import sys


@dataclass(frozen=True)
class Reference:
    voltage_v: float
    resistance_ohm: float
    capacitance_f: float

    def __post_init__(self) -> None:
        for value in (self.voltage_v, self.resistance_ohm, self.capacitance_f):
            if not isfinite(value) or value <= 0:
                raise ValueError("reference voltage, resistance, and capacitance must be positive")

    @property
    def time_constant_s(self) -> float:
        return self.resistance_ohm * self.capacitance_f

    def recover(self, droop_v: float, elapsed_s: float) -> float:
        return droop_v * exp(-elapsed_s / self.time_constant_s)

    def steady_peak(self, charge_c: float, period_s: float) -> float:
        # -expm1(-x) accurately evaluates 1 - exp(-x) for small positive x.
        return (charge_c / self.capacitance_f) / -expm1(-period_s / self.time_constant_s)


@dataclass(frozen=True)
class Sample:
    time_s: float
    pre_droop_v: float
    peak_droop_v: float
    code: int


def ideal_code(input_v: float, reference_v: float, bits: int) -> int:
    """Quantize an ideal single-ended unipolar converter."""
    if not isfinite(input_v) or input_v < 0:
        raise ValueError("input must be finite and non-negative")
    if not isfinite(reference_v) or reference_v <= 0:
        raise ValueError("reference must be finite and positive")
    if not 1 <= bits <= 32:
        raise ValueError("resolution must be between 1 and 32 bits")
    levels = 1 << bits
    return min(levels - 1, floor(min(input_v / reference_v, 1.0) * levels))


def train(reference: Reference, *, charge_c: float, period_s: float,
          count: int, input_v: float, bits: int) -> list[Sample]:
    """Group each conversion's load into one instantaneous charge withdrawal."""
    if not isfinite(charge_c) or charge_c < 0:
        raise ValueError("charge must be finite and non-negative")
    if not isfinite(period_s) or period_s <= 0 or count < 0:
        raise ValueError("period must be finite and positive and count non-negative")
    peak = 0.0
    observed = []
    for index in range(count):
        pre = reference.recover(peak, period_s)
        peak = pre + charge_c / reference.capacitance_f
        code = ideal_code(input_v, reference.voltage_v - peak, bits)
        observed.append(Sample(index * period_s, pre, peak, code))
    return observed


VREF_V = 4.096
INPUT_V = 3.000
BITS = 16
CHARGE_C = 100e-12
PERIOD_S = 2e-6
COUNT = 16
CASES = (
    ("baseline", Reference(VREF_V, 10.0, 1e-6), PERIOD_S),
    ("larger reservoir", Reference(VREF_V, 10.0, 4.7e-6), PERIOD_S),
    ("low-Z recharge", Reference(VREF_V, 0.3, 4.7e-6), PERIOD_S),
    ("slower sampling", Reference(VREF_V, 10.0, 1e-6), 10e-6),
)


def demo_cases() -> list[tuple[str, Reference, float, list[Sample]]]:
    return [(name, reference, period, train(reference, charge_c=CHARGE_C, period_s=period,
                                           count=COUNT, input_v=INPUT_V, bits=BITS))
            for name, reference, period in CASES]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", action="store_true", help="print conversion log")
    args = parser.parse_args()
    nominal = ideal_code(INPUT_V, VREF_V, BITS)
    if args.csv:
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(("case", "sample", "time_us", "pre_droop_uv", "peak_droop_uv", "code"))
        for name, _, _, samples in demo_cases():
            for n, sample in enumerate(samples, 1):
                writer.writerow((name, n, sample.time_s * 1e6, sample.pre_droop_v * 1e6,
                                 sample.peak_droop_v * 1e6, sample.code))
        return

    print(f"Nominal code: {nominal} | Nominal LSB: {VREF_V / (1 << BITS) * 1e6:.2f} uV")
    print(f"{'Case':20s} {'first [uV]':>11s} {'16th [uV]':>11s} "
          f"{'steady peak':>12s} {'steady avg':>12s} {'code delta':>11s}")
    for name, reference, period, samples in demo_cases():
        first, last = samples[0], samples[-1]
        peak_uv = reference.steady_peak(CHARGE_C, period) * 1e6
        mean_uv = reference.resistance_ohm * CHARGE_C / period * 1e6
        print(f"{name:20s} {first.peak_droop_v * 1e6:11.3f} {last.peak_droop_v * 1e6:11.3f} "
              f"{peak_uv:12.3f} {mean_uv:12.3f} {last.code - nominal:+11d}")


if __name__ == "__main__":
    main()
