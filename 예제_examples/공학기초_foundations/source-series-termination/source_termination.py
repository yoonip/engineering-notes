"""Compare probe waveforms along a lossless transmission line."""

import argparse
from collections import defaultdict
import csv
from dataclasses import dataclass
import math
import sys


@dataclass(frozen=True)
class Line:
    drive_v: float
    z0: float
    source_ohm: float
    load_ohm: float | None
    delay_ns: float

    def __post_init__(self) -> None:
        if not all(math.isfinite(x) for x in (self.drive_v, self.z0, self.source_ohm,
                                               self.delay_ns)):
            raise ValueError("line parameters must be finite")
        if self.z0 <= 0 or self.source_ohm < 0 or self.delay_ns <= 0:
            raise ValueError("Z0 and delay must be positive; source R cannot be negative")
        if self.load_ohm is not None and (not math.isfinite(self.load_ohm) or self.load_ohm < 0):
            raise ValueError("load R must be nonnegative and finite, or None for open")


@dataclass(frozen=True)
class Step:
    time_ns: float
    voltage: float


def probe_steps(line: Line, position: float, until_ns: float) -> list[Step]:
    """Return voltage after each arrival at fraction position along the line."""
    if not 0 <= position <= 1 or not math.isfinite(until_ns) or until_ns < 0:
        raise ValueError("position must be in [0, 1] and stop time must be finite and nonnegative")
    load = line.load_ohm
    gamma_load = 1.0 if load is None else (load - line.z0) / (load + line.z0)
    gamma_source = (line.source_ohm - line.z0) / (line.source_ohm + line.z0)
    outward = line.drive_v * line.z0 / (line.source_ohm + line.z0)
    increments: dict[float, float] = defaultdict(float)

    for trip in range(int(until_ns / (2 * line.delay_ns)) + 1):
        outward_ns = (2 * trip + position) * line.delay_ns
        reflected_ns = (2 * trip + 2 - position) * line.delay_ns
        if outward_ns <= until_ns:
            increments[outward_ns] += outward
        if reflected_ns <= until_ns:
            increments[reflected_ns] += outward * gamma_load
        outward *= gamma_load * gamma_source
        if outward == 0.0:
            break

    voltage = 0.0
    levels = []
    for time, increment in sorted(increments.items()):
        if increment != 0.0:
            voltage += increment
            levels.append(Step(time, voltage))
    return levels


DRIVE_V = 3.3
Z0 = 50.0
DELAY_NS = 1.0
SCOPE_NS = 8.0
HIGH_MIN_V = 2.31

PROBES = {"near": 0.0, "middle": 0.5, "far": 1.0}
CASES = {
    "no series resistor": Line(DRIVE_V, Z0, 20.0, None, DELAY_NS),
    "matched source": Line(DRIVE_V, Z0, 50.0, None, DELAY_NS),
    "extra source resistance": Line(DRIVE_V, Z0, 120.0, None, DELAY_NS),
    "50-ohm load to ground": Line(DRIVE_V, Z0, 20.0, 50.0, DELAY_NS),
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", action="store_true", help="report each probe transition")
    args = parser.parse_args()

    if args.csv:
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(("case", "probe", "time_ns", "voltage_v"))
        for case, line in CASES.items():
            for label, pos in PROBES.items():
                writer.writerows((case, label, step.time_ns, step.voltage)
                                 for step in probe_steps(line, pos, SCOPE_NS))
        return

    for case, line in CASES.items():
        receiver = probe_steps(line, PROBES["far"], SCOPE_NS)
        first = receiver[0]
        high = next(step.time_ns for step in receiver if step.voltage >= HIGH_MIN_V)
        print(f"{case:25} first far: {first.voltage:.6f} V at {first.time_ns:g} ns;"
              f" first reaches {HIGH_MIN_V:.2f} V: {high:g} ns")
    for label, position in PROBES.items():
        steps = probe_steps(CASES["matched source"], position, SCOPE_NS)
        levels = " -> ".join(f"{s.voltage:.2f} V at {s.time_ns:g} ns" for s in steps)
        print(f"matched source [{label}]: {levels}")


if __name__ == "__main__":
    main()
