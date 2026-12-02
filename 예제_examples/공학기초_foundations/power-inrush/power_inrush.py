"""Compare capacitor charging through a resistor and an ideal linear pass stage."""

from dataclasses import dataclass
from math import exp, expm1, isfinite, log1p


@dataclass(frozen=True)
class Startup:
    supply_v: float = 5.0
    capacitor_f: float = 470e-6
    resistance_ohm: float = 2.0
    ramp_s: float = 10e-3
    initial_v: float = 0.0

    def __post_init__(self):
        values = (self.supply_v, self.capacitor_f, self.resistance_ohm,
                  self.ramp_s, self.initial_v)
        if not all(isfinite(value) for value in values):
            raise ValueError("all parameters must be finite")
        if min(self.capacitor_f, self.resistance_ohm, self.ramp_s) <= 0:
            raise ValueError("capacitance, path resistance and ramp time must be positive")
        if not 0 <= self.initial_v <= self.supply_v:
            raise ValueError("require 0 <= initial voltage <= supply voltage")

    @property
    def voltage_change(self) -> float:
        return self.supply_v - self.initial_v

    @property
    def tau_s(self) -> float:
        return self.resistance_ohm * self.capacitor_f

    @property
    def charge_c(self) -> float:
        return self.capacitor_f * self.voltage_change

    @property
    def resistive_peak_a(self) -> float:
        return self.voltage_change / self.resistance_ohm

    @property
    def ramp_peak_a(self) -> float:
        return self.charge_c / self.ramp_s

    def resistive_time_s(self, fraction: float) -> float:
        if not 0 <= fraction < 1:
            raise ValueError("the RC fraction must be in the interval [0, 1)")
        return -self.tau_s * log1p(-fraction)

    def resistive(self, time_s: float) -> tuple[float, float, float]:
        """Return capacitor voltage, source current and path loss at a time."""
        time_s = checked_time(time_s)
        remaining = self.voltage_change * exp(-time_s / self.tau_s)
        voltage = self.initial_v - self.voltage_change * expm1(-time_s / self.tau_s)
        current = remaining / self.resistance_ohm
        return voltage, current, remaining * current

    def linear_ramp(self, time_s: float) -> tuple[float, float, float]:
        """Return capacitor voltage, source current and pass-stage loss."""
        time_s = checked_time(time_s)
        if time_s >= self.ramp_s:
            return self.supply_v, 0.0, 0.0
        voltage = self.initial_v + self.voltage_change * (time_s / self.ramp_s)
        return voltage, self.ramp_peak_a, (self.supply_v - voltage) * self.ramp_peak_a


def checked_time(time_s: float) -> float:
    if not isfinite(time_s) or time_s < 0:
        raise ValueError("time must be finite and nonnegative")
    return time_s


def minimum_ramp_s(startup: Startup, source_limit_a: float, other_peak_a: float) -> float:
    """Reserve simultaneous current for other circuitry before allocating it to C."""
    if (not isfinite(source_limit_a) or not isfinite(other_peak_a)
            or not 0 <= other_peak_a < source_limit_a):
        raise ValueError("source limit must leave a positive charging budget")
    return startup.charge_c / (source_limit_a - other_peak_a)


def main() -> None:
    nominal = Startup()
    corner = Startup(capacitor_f=564e-6, ramp_s=8e-3)
    warm = Startup(initial_v=2.0)
    source_limit_a, other_peak_a = 0.35, 0.10

    print("case                 RC peak(A)  ramp peak(A)  total ramp(A)")
    for label, setup in (("nominal", nominal), ("C+20%, ramp-20%", corner),
                         ("precharged to 2 V", warm)):
        print(f"{label:20} {setup.resistive_peak_a:10.4f} {setup.ramp_peak_a:13.4f}"
              f" {setup.ramp_peak_a + other_peak_a:14.4f}")
    print(f"nominal RC 10-90%: {1e3 * (nominal.resistive_time_s(0.9) - nominal.resistive_time_s(0.1)):.3f} ms")
    print(f"nominal linear ramp 10-90%: {1e3 * 0.8 * nominal.ramp_s:.3f} ms")
    print(f"minimum nominal ramp: {1e3 * minimum_ramp_s(nominal, source_limit_a, other_peak_a):.3f} ms")
    print(f"minimum C+20% ramp: {1e3 * minimum_ramp_s(corner, source_limit_a, other_peak_a):.3f} ms")
    print(f"initial pass-stage dissipation: {nominal.linear_ramp(0)[2]:.3f} W")


if __name__ == "__main__":
    main()
