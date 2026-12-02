"""Generate and inspect isolated, synthetic single-byte UART captures."""

from argparse import ArgumentParser
from bisect import bisect_left
from dataclasses import dataclass


BIT_MARKER = 0x55
PLANNED_BAUD = 115_200
SAMPLE_STEP_US = 0.125
FRAME_START_US = 10.0
SOC_HIGH_V = 1.8
CONNECTOR_HIGH_V = 3.3


@dataclass(frozen=True)
class Scenario:
    e0_seen: bool
    soc_baud: int | None
    connector_baud: int | None
    capture_us: float = 200.0


CASES = {
    "normal": Scenario(True, 115_200, 115_200),
    "path_open": Scenario(True, 115_200, None),
    "other_baud": Scenario(True, 57_600, 57_600),
    "no_tx": Scenario(True, None, None),
    "truncated": Scenario(True, 115_200, 115_200, capture_us=45.0),
}


@dataclass(frozen=True)
class Sample:
    time_us: float
    soc_v: float
    connector_v: float


@dataclass(frozen=True)
class Reading:
    status: str
    baud: float | None = None
    value: int | None = None

    def display(self) -> str:
        if self.status != "complete":
            return self.status
        return f"0x{self.value:02X} @ {self.baud:,.0f} bit/s"


def model_voltage(time_us: float, baud: int | None, high_v: float) -> float:
    """Return an ideal NRZ voltage, without propagation delay or noise."""
    if baud is None or time_us < FRAME_START_US:
        return high_v
    bit_index = int((time_us - FRAME_START_US) * baud / 1_000_000)
    if bit_index == 0:
        return 0.0
    if bit_index <= 8:
        return high_v * ((BIT_MARKER >> (bit_index - 1)) & 1)
    return high_v


def generate_capture(case: Scenario) -> tuple[Sample, ...]:
    samples = []
    for index in range(round(case.capture_us / SAMPLE_STEP_US) + 1):
        time_us = index * SAMPLE_STEP_US
        samples.append(
            Sample(
                time_us,
                model_voltage(time_us, case.soc_baud, SOC_HIGH_V),
                model_voltage(time_us, case.connector_baud, CONNECTOR_HIGH_V),
            )
        )
    return tuple(samples)


def read_marker(
    times_us: tuple[float, ...], voltages: tuple[float, ...], threshold_v: float
) -> Reading:
    """Read one isolated 0x55 marker with a high pre-trigger idle interval."""
    levels = tuple(int(voltage >= threshold_v) for voltage in voltages)
    if not levels:
        return Reading("empty_capture")
    if levels[0] != 1:
        return Reading("no_initial_idle_high")
    edge_times = [
        times_us[index]
        for index in range(1, len(levels))
        if levels[index] != levels[index - 1]
    ]
    if not edge_times:
        return Reading("idle_high")
    if len(edge_times) < 10:
        return Reading("incomplete_or_unrecognized")
    if len(edge_times) > 10:
        return Reading("unexpected_edge_count")

    start_us = edge_times[0]
    bit_us = (edge_times[-1] - start_us) / 9
    for left, right in zip(edge_times, edge_times[1:]):
        if abs((right - left) - bit_us) > 0.05 * bit_us:
            return Reading("uneven_marker_timing")
    if times_us[-1] < start_us + 10 * bit_us:
        return Reading("incomplete_stop_interval")

    positions = tuple(
        bisect_left(times_us, start_us + (index + 0.5) * bit_us)
        for index in range(10)
    )
    bits = tuple(levels[position] for position in positions)
    if bits[0] != 0 or bits[-1] != 1:
        return Reading("invalid_start_or_stop")
    value = sum(bit << index for index, bit in enumerate(bits[1:9]))
    if value != BIT_MARKER:
        return Reading("unexpected_marker")
    return Reading("complete", 1_000_000 / bit_us, value)


def investigate(samples: tuple[Sample, ...]) -> tuple[Reading, Reading, str]:
    times_us = tuple(sample.time_us for sample in samples)
    soc = read_marker(times_us, tuple(sample.soc_v for sample in samples), 0.9)
    connector = read_marker(
        times_us, tuple(sample.connector_v for sample in samples), 1.65
    )
    if soc.status == connector.status == "idle_high":
        return soc, connector, "NO_TX_OBSERVED"
    if soc.status == "complete" and connector.status == "idle_high":
        return soc, connector, "ACTIVITY_ONLY_AT_TP_A"
    if soc.baud is None or connector.baud is None:
        return soc, connector, "INCONCLUSIVE"
    if abs(soc.baud - connector.baud) > 0.02 * soc.baud:
        return soc, connector, "INCONCLUSIVE"
    if abs(soc.baud - PLANNED_BAUD) > 0.02 * PLANNED_BAUD:
        return soc, connector, "RATE_DIFFERS_FROM_PLAN"
    return soc, connector, "MARKER_PRESENT_AT_BOTH_POINTS"


def verify() -> None:
    expected = {
        "normal": ("MARKER_PRESENT_AT_BOTH_POINTS", 115_200),
        "path_open": ("ACTIVITY_ONLY_AT_TP_A", 115_200),
        "other_baud": ("RATE_DIFFERS_FROM_PLAN", 57_600),
        "no_tx": ("NO_TX_OBSERVED", None),
        "truncated": ("INCONCLUSIVE", None),
    }
    for name, (classification, baud) in expected.items():
        soc, connector, actual = investigate(generate_capture(CASES[name]))
        if actual != classification or ((soc.baud is None) != (baud is None)):
            raise AssertionError((name, actual, soc, connector))
        if baud is not None and (soc.value != 0x55 or abs(soc.baud - baud) > 180):
            raise AssertionError((name, soc))

    # Independent fixture: ten 10 us bits and a stop interval plus idle.
    times = tuple(float(value) for value in range(0, 121))
    voltages = tuple(
        1.8 if time < 10 or time >= 110 else (0.0, 1.8)[int((time - 10) // 10) % 2]
        for time in times
    )
    reading = read_marker(times, voltages, 0.9)
    if reading != Reading("complete", 100_000.0, 0x55):
        raise AssertionError(reading)
    shortened = read_marker(times[:105], voltages[:105], 0.9)
    if shortened.status != "incomplete_stop_interval":
        raise AssertionError(shortened)
    print("PASS 5 scenarios, independent 100,000 bit/s marker, and cutoff")


def main() -> None:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", help="check known outcomes")
    args = parser.parse_args()

    for name, case in CASES.items():
        soc, connector, status = investigate(generate_capture(case))
        print(
            f"{name}: E0={'yes' if case.e0_seen else 'no'}, "
            f"TP-A={soc.display()}, TP-B={connector.display()} -> {status}"
        )
    if args.verify:
        verify()


if __name__ == "__main__":
    main()
