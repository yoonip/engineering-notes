"""Model a divider that schedules ticks on integer source-clock edges."""

import argparse
import csv
import sys
from fractions import Fraction
from itertools import accumulate
from math import floor


SOURCE_HZ = 48_000_000
TARGET_BAUD = 115_200
OVERSAMPLE = 16
UART_SCALE = 64


class FractionalDivider:
    def __init__(self, integer_divisor: int, fraction: int, scale: int) -> None:
        if integer_divisor < 1 or scale < 1 or not 0 <= fraction < scale:
            raise ValueError("require divisor >= 1 and 0 <= fraction < scale")
        self.integer_divisor = integer_divisor
        self.fraction = fraction
        self.scale = scale
        self.remainder = 0

    def next_period(self) -> int:
        self.remainder += self.fraction
        if self.remainder >= self.scale:
            self.remainder -= self.scale
            return self.integer_divisor + 1
        return self.integer_divisor

    def periods(self, count: int) -> list[int]:
        if count < 0:
            raise ValueError("count must be non-negative")
        return [self.next_period() for _ in range(count)]


def nearest_divisor_fields(requested: Fraction, scale: int) -> tuple[int, int]:
    """Round to the nearest multiple of 1/scale, with ties rounded up."""
    if requested < 1 or scale < 1:
        raise ValueError("require divisor >= 1 and scale >= 1")
    scaled = requested * scale
    rounded = floor(scaled + Fraction(1, 2))
    return divmod(rounded, scale)


def baud_for_divisor(source_hz: int, oversample: int, divisor: Fraction) -> Fraction:
    if source_hz <= 0 or oversample <= 0 or divisor < 1:
        raise ValueError("invalid clock or divisor")
    return Fraction(source_hz, oversample) / divisor


def bit_edges(divider: FractionalDivider, oversample: int, bits: int) -> list[int]:
    if oversample < 1 or bits < 0:
        raise ValueError("require oversample >= 1 and bits >= 0")
    bit_periods = [sum(divider.periods(oversample)) for _ in range(bits)]
    return [0, *accumulate(bit_periods)]


def uart_example() -> tuple[Fraction, tuple[int, int], tuple[int, int]]:
    requested = Fraction(SOURCE_HZ, OVERSAMPLE * TARGET_BAUD)
    return requested, nearest_divisor_fields(requested, 1), nearest_divisor_fields(requested, UART_SCALE)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", action="store_true", help="print UART bit edge timings")
    args = parser.parse_args()

    requested, integer_fields, fractional_fields = uart_example()
    integer = Fraction(integer_fields[0])
    fractional = Fraction(fractional_fields[0]) + Fraction(fractional_fields[1], UART_SCALE)
    integer_edges = bit_edges(FractionalDivider(*integer_fields, 1), OVERSAMPLE, 10)
    fractional_edges = bit_edges(FractionalDivider(*fractional_fields, UART_SCALE), OVERSAMPLE, 10)
    if args.csv:
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(("bit_boundary", "ideal_cycles", "integer_cycles", "fractional_cycles"))
        for k, (whole_edge, fractional_edge) in enumerate(zip(integer_edges, fractional_edges)):
            writer.writerow((k, str(k * requested * OVERSAMPLE), whole_edge, fractional_edge))
        return

    model = FractionalDivider(2, 3, 8)
    periods = model.periods(8)
    print(f"2 + 3/8 periods: {periods}; total source cycles: {sum(periods)}")
    print(f"UART desired divisor: {requested} ({float(requested):.9f})")
    for divisor in (integer, fractional):
        baud = baud_for_divisor(SOURCE_HZ, OVERSAMPLE, divisor)
        ppm = (baud / TARGET_BAUD - 1) * 1_000_000
        print(f"divisor {str(divisor):>7}: baud={float(baud):.4f}, error={float(ppm):+.2f} ppm")
    print(f"bit-edge cycles after 10 bits: integer={integer_edges[-1]}, fractional={fractional_edges[-1]}, "
          f"ideal={10 * requested * OVERSAMPLE}")


if __name__ == "__main__":
    main()
