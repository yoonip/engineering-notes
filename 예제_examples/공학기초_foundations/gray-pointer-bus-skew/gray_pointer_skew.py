"""Model fixed bit-path delays and sampling of a Gray-coded FIFO pointer."""

import argparse
import csv
import sys
from dataclasses import astuple, dataclass

SOURCE_PERIOD = 8          # One tick is 0.5 ns.
DESTINATION_PERIOD = 12
PHASES = tuple(range(1, DESTINATION_PERIOD, 2))


def gray(value: int) -> int:
    if value < 0:
        raise ValueError("pointer must be nonnegative")
    return value ^ (value >> 1)


def binary(code: int) -> int:
    if code < 0:
        raise ValueError("code must be nonnegative")
    value = 0
    while code:
        value ^= code
        code >>= 1
    return value


@dataclass(frozen=True)
class Change:
    tick: int
    bit: int
    level: int


@dataclass(frozen=True)
class Sample:
    tick: int
    arrived: int
    first: int
    second: int


def route_changes(pointers: tuple[int, ...], period: int,
                  delays: tuple[int, ...]) -> list[Change]:
    """Transport each registered Gray transition through its own fixed delay."""
    if period <= 0 or not delays or any(delay < 0 for delay in delays):
        raise ValueError("a positive period and nonnegative bit delays are required")
    if any(not 0 <= pointer < 1 << len(delays) for pointer in pointers):
        raise ValueError("pointer does not fit the modeled bus")
    changes = []
    previous = 0
    for sequence, pointer in enumerate(pointers):
        code = gray(pointer)
        for bit, delay in enumerate(delays):
            if (previous ^ code) & (1 << bit):
                changes.append(Change(sequence * period + delay, bit, (code >> bit) & 1))
        previous = code
    return sorted(changes, key=lambda change: change.tick)


def capture(changes: list[Change], period: int, phase: int, edges: int) -> list[Sample]:
    """Tick both receiver stages; stage 2 takes the old stage-1 value."""
    if period <= 0 or not 0 <= phase < period or edges < 1:
        raise ValueError("invalid receive clock")
    arrived = first = second = 0
    cursor = 0
    rows = []
    for tick in range(phase, phase + period * edges, period):
        while cursor < len(changes) and changes[cursor].tick <= tick:
            change = changes[cursor]
            mask = 1 << change.bit
            arrived = (arrived & ~mask) | (change.level << change.bit)
            cursor += 1
        first, second = arrived, first
        rows.append(Sample(tick, arrived, first, second))
    return rows


def example(delays: tuple[int, ...], phase: int) -> list[Sample]:
    return capture(route_changes((1, 2), SOURCE_PERIOD, delays),
                   DESTINATION_PERIOD, phase, 5)


CASES = {
    "reordered": (14, 2, 2),   # bit 0 arrives at 7 ns; bit 1 at 5 ns.
    "bounded": (6, 2, 2),      # bit 0 arrives at 3 ns; bit 1 at 5 ns.
    "same_common_delay": (16, 16, 16),
}


def bad_phases(delays: tuple[int, ...]) -> tuple[float, ...]:
    return tuple(phase / 2 for phase in PHASES
                 if any(binary(s.second) == 3 for s in example(delays, phase)))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", action="store_true", help="print receiver samples at phase 5.5 ns")
    args = parser.parse_args()
    if args.csv:
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(("case", "tick_in_half_ns", "arrived_gray", "ff1_gray", "ff2_gray"))
        for name, delays in CASES.items():
            writer.writerows((name, *astuple(sample)) for sample in example(delays, 11))
        return
    print("Sender binary pointer: 0 -> 1 (0 ns) -> 2 (4 ns)")
    for name, delays in CASES.items():
        sequence = " ".join(f"{row.second:03b}" for row in example(delays, 11))
        print(f"{name:18} false-pointer phases={bad_phases(delays)!s:12} "
              f"FF2 at phase 5.5 ns: {sequence}")


if __name__ == "__main__":
    main()
