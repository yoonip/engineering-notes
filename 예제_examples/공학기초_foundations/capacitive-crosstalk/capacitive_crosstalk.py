"""Analytical response of one input node coupled to an ideal voltage ramp."""

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class CoupledInput:
    """Capacitances in farads and resistance in ohms."""

    mutual_f: float
    input_f: float
    bias_ohm: float

    def __post_init__(self):
        if not all(math.isfinite(value) for value in (self.mutual_f, self.input_f, self.bias_ohm)):
            raise ValueError("circuit parameters must be finite")
        if self.mutual_f < 0 or self.input_f <= 0 or self.bias_ohm <= 0:
            raise ValueError("require Cm >= 0, Cv > 0, R > 0")

    @property
    def tau_s(self):
        return self.bias_ohm * (self.mutual_f + self.input_f)

    def voltage(self, time_s, swing_v, rise_s):
        """Return the deviation from the input bias, in volts."""
        if not all(math.isfinite(value) for value in (time_s, swing_v, rise_s)) or rise_s < 0:
            raise ValueError("require a finite time, swing and nonnegative rise time")
        if time_s < 0:
            return 0.0

        tau = self.tau_s
        step_v = swing_v * self.mutual_f / (self.mutual_f + self.input_f)
        if rise_s == 0:
            return step_v * math.exp(-time_s / tau)

        elapsed = min(time_s, rise_s)
        fraction = -math.expm1(-elapsed / tau) / (rise_s / tau)
        return step_v * fraction * math.exp(-(time_s - elapsed) / tau)


if __name__ == "__main__":
    cases = (
        ("ideal step", 0, 4.5, 2000),
        ("fast edge", 1, 4.5, 2000),
        ("one time constant", 10, 4.5, 2000),
        ("slow edge", 40, 4.5, 2000),
        ("stronger pull", 10, 4.5, 500),
        ("added capacitance", 1, 9.5, 2000),
    )
    print("Case                 | Tr [ns] | Cv [pF] | R [ohm] | tau [ns] | peak [mV]")
    for label, rise_ns, input_pf, bias_ohm in cases:
        model = CoupledInput(0.5e-12, input_pf * 1e-12, bias_ohm)
        rise_s = rise_ns * 1e-9
        peak_mv = 1e3 * model.voltage(rise_s, 3.3, rise_s)
        print(f"{label:20} | {rise_ns:7.1f} | {input_pf:7.1f} | {bias_ohm:7} | "
              f"{model.tau_s * 1e9:8.1f} | {peak_mv:9.3f}")
