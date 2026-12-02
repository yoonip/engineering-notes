"""Exact DC model of voltage-sense points on a low-resistance fixture."""

from dataclasses import dataclass, replace
from enum import Enum
from fractions import Fraction


Scalar = int | Fraction


class Tap(Enum):
    INSTRUMENT = (0, 5)
    PCB_PADS = (1, 4)
    ELEMENT = (2, 3)


@dataclass(frozen=True)
class Fixture:
    element_mohm: Scalar = 8
    force_left_mohm: Scalar = 45
    force_right_mohm: Scalar = 55
    pad_left_mohm: Scalar = 1
    pad_right_mohm: Scalar = 1
    bypass_mohm: Scalar | None = None

    def __post_init__(self):
        if self.element_mohm <= 0:
            raise ValueError("the element resistance must be positive")
        if min(self.force_left_mohm, self.force_right_mohm,
               self.pad_left_mohm, self.pad_right_mohm) < 0:
            raise ValueError("series resistances cannot be negative")
        if self.bypass_mohm is not None and self.bypass_mohm <= 0:
            raise ValueError("the bypass resistance must be positive")

    def segments_mohm(self) -> tuple[Scalar, ...]:
        center = Fraction(self.element_mohm)
        if self.bypass_mohm is not None:
            center = 1 / (1 / center + 1 / Fraction(self.bypass_mohm))
        return (self.force_left_mohm, self.pad_left_mohm, center,
                self.pad_right_mohm, self.force_right_mohm)

    def node_voltages_uv(self, current_ma: Scalar) -> tuple[Fraction, ...]:
        """Use the rightmost force terminal as the zero-voltage reference."""
        potentials = [Fraction(0)]
        for resistance in reversed(self.segments_mohm()):
            potentials.append(potentials[-1] + current_ma * resistance)
        return tuple(reversed(potentials))

    def read(
        self, tap: Tap, current_ma: Scalar, thermal_offset_uv: Scalar
    ) -> "Reading":
        high, low = tap.value
        nodes = self.node_voltages_uv(current_ma)
        return Reading(current_ma, nodes[high] - nodes[low] + thermal_offset_uv)


@dataclass(frozen=True)
class Reading:
    current_ma: Scalar
    voltage_uv: Scalar


def reverse(first: Reading, second: Reading) -> tuple[Fraction, Fraction]:
    """Return the fitted resistance (mΩ) and intercept (µV)."""
    if first.current_ma <= 0 or second.current_ma >= 0:
        raise ValueError("a positive and a negative current are required")
    slope = Fraction(first.voltage_uv - second.voltage_uv,
                     first.current_ma - second.current_ma)
    offset = first.voltage_uv - first.current_ma * slope
    return slope, offset


def main() -> None:
    fixture = Fixture()
    print("network / sense points       V+ (uV)   V- (uV)    V+/I+ (mOhm)   reversal (mOhm)")
    for name, network in (("isolated", fixture),
                          ("bypass", replace(fixture, bypass_mohm=Fraction(24)))):
        for tap in Tap:
            plus = network.read(tap, Fraction(100), Fraction(60))
            minus = network.read(tap, Fraction(-100), Fraction(60))
            slope, _ = reverse(plus, minus)
            print(f"{name:8} / {tap.name:10} "
                  f"{float(plus.voltage_uv):10.1f} {float(minus.voltage_uv):9.1f} "
                  f"{float(plus.voltage_uv / plus.current_ma):15.3f} {float(slope):17.3f}")

    first = fixture.read(Tap.ELEMENT, Fraction(100), Fraction(60))
    later = fixture.read(Tap.ELEMENT, Fraction(-100), Fraction(80))
    print(f"20 uV offset drift: {float(reverse(first, later)[0]):.3f} mOhm")


if __name__ == "__main__":
    main()
