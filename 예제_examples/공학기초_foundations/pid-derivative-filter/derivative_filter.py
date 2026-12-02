"""Reproduce derivative kick, measurement slope and sampled-noise gain."""

from dataclasses import dataclass
from math import isfinite


SAMPLE_PERIOD = 0.01
FILTER_TIME = 0.04
DERIVATIVE_GAIN = 0.02


class Derivative:
    """Backward-Euler derivative filter with a weighted reference input."""

    def __init__(self, dt: float, tau: float, gain: float, weight: float) -> None:
        if not all(isfinite(value) for value in (dt, tau, gain, weight)):
            raise ValueError("parameters must be finite")
        if dt <= 0 or tau < 0 or gain < 0 or not 0 <= weight <= 1:
            raise ValueError("require dt > 0, tau >= 0, gain >= 0 and 0 <= weight <= 1")
        self.weight = weight
        self.decay = tau / (tau + dt)
        self.difference_gain = gain / (tau + dt)
        self.previous = None
        self.value = 0.0

    def update(self, reference: float, measurement: float) -> float:
        if not isfinite(reference) or not isfinite(measurement):
            raise ValueError("samples must be finite")
        x = self.weight * reference - measurement
        if self.previous is not None:
            self.value = self.decay * self.value + self.difference_gain * (x - self.previous)
        self.previous = x
        return self.value


@dataclass(frozen=True)
class Case:
    label: str
    reference: tuple[float, ...]
    measurement: tuple[float, ...]


def examples() -> tuple[Case, ...]:
    return (
        Case("reference step", (0.0,) * 5 + (1.0,) * 45, (0.0,) * 50),
        Case("measurement ramp", (0.0,) * 50,
             tuple(max(0, i - 4) * SAMPLE_PERIOD * 0.5 for i in range(50))),
        Case("alternating measurement noise", (0.0,) * 70,
             tuple(0.02 * (-1) ** i for i in range(70))),
    )


def run(case: Case, tau: float, weight: float) -> list[float]:
    derivative = Derivative(SAMPLE_PERIOD, tau, DERIVATIVE_GAIN, weight)
    return [derivative.update(r, y) for r, y in zip(case.reference, case.measurement, strict=True)]


def main() -> None:
    step, ramp, noise = examples()
    error_raw = run(step, tau=0.0, weight=1.0)
    error_filtered = run(step, tau=FILTER_TIME, weight=1.0)
    measured = run(step, tau=FILTER_TIME, weight=0.0)
    ramp_raw = run(ramp, tau=0.0, weight=0.0)
    ramp_filtered = run(ramp, tau=FILTER_TIME, weight=0.0)
    noise_raw = run(noise, tau=0.0, weight=0.0)
    noise_filtered = run(noise, tau=FILTER_TIME, weight=0.0)
    print(f"reference step D: error raw={error_raw[5]:+.6f}, "
          f"error filtered={error_filtered[5]:+.6f}, measurement filtered={measured[5]:+.6f}")
    print(f"measurement ramp D: raw first={ramp_raw[5]:+.6f}, "
          f"filtered first={ramp_filtered[5]:+.6f}, filtered fifth={ramp_filtered[9]:+.6f}")
    print(f"alternating-noise D amplitude (last 8): raw={max(map(abs, noise_raw[-8:])):.6f}, "
          f"filtered={max(map(abs, noise_filtered[-8:])):.6f}")


if __name__ == "__main__":
    main()
