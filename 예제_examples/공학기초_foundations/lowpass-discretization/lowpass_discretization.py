"""Compare three discrete versions of a first-order analog low-pass filter."""

from cmath import exp as complex_exp
from dataclasses import dataclass
from math import atan, exp, expm1, isfinite, log10, pi, tan


@dataclass(frozen=True)
class LowPass:
    sample_hz: float
    pole: float
    b0: float
    b1: float

    def response(self, frequency_hz: float) -> complex:
        if not 0 <= frequency_hz <= self.sample_hz / 2:
            raise ValueError("frequency must be between DC and Nyquist")
        if frequency_hz == self.sample_hz / 2:
            delay = -1.0
        else:
            delay = complex_exp(-2j * pi * (frequency_hz / self.sample_hz))
        return (self.b0 + self.b1 * delay) / (1 - self.pole * delay)


@dataclass
class LowPassState:
    design: LowPass
    previous_input: float = 0.0
    previous_output: float = 0.0

    def update(self, sample: float) -> float:
        c = self.design
        weighted_input = c.b0 * sample + c.b1 * self.previous_input
        output = c.pole * self.previous_output + weighted_input
        self.previous_input = sample
        self.previous_output = output
        return output


def designs(sample_hz: float, cutoff_hz: float) -> dict[str, LowPass]:
    if not isfinite(sample_hz) or not 0 < cutoff_hz < sample_hz / 2:
        raise ValueError("require finite sample rate and 0 < cutoff < Nyquist")
    normalized_cutoff = pi * (cutoff_hz / sample_hz)
    decay = exp(-2 * normalized_cutoff)
    hold_gain = -expm1(-2 * normalized_cutoff)
    ratios = {
        "Tustin": normalized_cutoff,
        "Prewarped Tustin": tan(normalized_cutoff),
    }
    # At index n, the held-input model uses u[n-1], which acted over the preceding interval.
    filters = {"ZOH": LowPass(sample_hz, decay, 0.0, hold_gain)}
    for name, ratio in ratios.items():
        gain = ratio / (1 + ratio)
        filters[name] = LowPass(sample_hz, (1 - ratio) / (1 + ratio), gain, gain)
    if any(abs(design.pole) >= 1 for design in filters.values()):
        raise ValueError("cutoff is too close to a frequency endpoint for these coefficients")
    return filters


def main() -> None:
    sample_hz, cutoff_hz = 1000.0, 300.0
    corner_hz = sample_hz * atan(pi * (cutoff_hz / sample_hz)) / pi
    print(f"Sample rate: {sample_hz:.0f} Hz | Analog corner: {cutoff_hz:.0f} Hz")
    print(f"Ordinary Tustin digital corner: {corner_hz:.3f} Hz")
    for name, design in designs(sample_hz, cutoff_hz).items():
        gain_db = 20 * log10(abs(design.response(cutoff_hz)))
        nyquist_gain = abs(design.response(sample_hz / 2))
        state = LowPassState(design)
        step = [state.update(1.0) for _ in range(4)]
        print(f"{name:16s} at 300 Hz {gain_db:+.3f} dB | Nyquist gain {nyquist_gain:.6f}")
        print("  step n=0..3: " + ", ".join(f"{sample:.6f}" for sample in step))


if __name__ == "__main__":
    main()
