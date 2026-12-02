"""Decode synthetic one-transaction SPI boot captures without accessing hardware."""

import argparse
import csv
from dataclasses import dataclass, fields
from pathlib import Path


@dataclass(frozen=True)
class Sample:
    time_ns: int
    reset_n: int
    cs_n: int
    sclk: int
    mosi: int
    miso_flash: int
    miso_soc: int
    loader: int


@dataclass(frozen=True)
class Result:
    status: str
    request: bytes = b""
    flash: bytes = b""
    soc: bytes = b""
    marker_ns: int | None = None


START_NS = -200
END_NS = 14_000
SAMPLE_NS = 20
BIT_NS = 160
EXPECTED_REQUEST = bytes.fromhex("03 00 10 00")
EXPECTED_PREFIX = bytes.fromhex("42 4f 4f 54")
COLUMN_NAMES = tuple(item.name for item in fields(Sample))


def to_bits(data):
    return [(byte >> shift) & 1 for byte in data for shift in range(7, -1, -1)]


def from_bits(bits):
    return bytes(
        sum(bit << shift for bit, shift in zip(bits[start:start + 8], range(7, -1, -1)))
        for start in range(0, len(bits), 8)
    )


def diagnose(samples):
    times = [row.time_ns for row in samples]
    if START_NS not in times or END_NS not in times or 0 not in times:
        return Result("CAPTURE_WINDOW_INCOMPLETE")
    if any(not 0 < b - a <= SAMPLE_NS for a, b in zip(times, times[1:])):
        return Result("CAPTURE_SAMPLING_INVALID")
    samples = [row for row in samples if START_NS <= row.time_ns <= END_NS]
    if any(row.reset_n != int(row.time_ns >= 0) for row in samples):
        return Result("RESET_ALIGNMENT_UNVERIFIED")
    if any(row.cs_n == 0 for row in samples if row.time_ns <= 0):
        return Result("SELECTION_ALREADY_ACTIVE")
    if any(row.sclk for row in samples if row.cs_n):
        return Result("IDLE_CLOCK_OUTSIDE_MODEL")

    selections = [
        i for i in range(1, len(samples))
        if samples[i - 1].cs_n == 1 and samples[i].cs_n == 0
    ]
    if not selections:
        return Result("NO_SELECTION_OBSERVED")
    if len(selections) != 1:
        return Result("MULTIPLE_SELECTIONS_OUTSIDE_MODEL")
    start = selections[0]
    end = next((i for i in range(start + 1, len(samples)) if samples[i].cs_n), None)
    if end is None:
        return Result("TRANSACTION_END_UNOBSERVED")

    rises = [
        samples[i] for i in range(start + 1, end)
        if samples[i - 1].sclk == 0 and samples[i].sclk == 1
    ]
    if samples[start].sclk != 0 or samples[end - 1].sclk != 0:
        return Result("CLOCK_AT_SELECT_BOUNDARY_UNRESOLVED")
    if len(rises) != 64:
        return Result("UNEXPECTED_CLOCK_COUNT")

    request = from_bits([row.mosi for row in rises[:32]])
    flash = from_bits([row.miso_flash for row in rises[32:]])
    soc = from_bits([row.miso_soc for row in rises[32:]])
    marker_ns = next((row.time_ns for row in samples if row.loader), None)

    if request != EXPECTED_REQUEST:
        status = "REQUEST_MISMATCH"
    elif flash != soc:
        status = "RETURN_PATH_DISAGREEMENT"
    elif flash != EXPECTED_PREFIX:
        status = "PREFIX_MISMATCH_AT_BOTH_POINTS"
    elif marker_ns is None:
        status = "LOADER_MARKER_NOT_OBSERVED"
    elif marker_ns <= samples[end].time_ns:
        status = "LOADER_MARKER_ORDER_UNVERIFIED"
    else:
        status = "LOADER_MARKER_OBSERVED"
    return Result(status, request, flash, soc, marker_ns)


def simulate(
    *, request=EXPECTED_REQUEST, payload=EXPECTED_PREFIX,
    break_return=False, select=True, marker_ns=11_800, end_ns=END_NS,
    clock_count=64, keep_selected=False,
):
    """Compose teaching fixtures with steady values between ideal signal changes."""
    command = to_bits(request)
    response = to_bits(payload)
    start_ns = 1_000
    clock_end = start_ns + clock_count * BIT_NS
    for t in range(START_NS, end_ns + 1, SAMPLE_NS):
        selected = select and t >= start_ns and (keep_selected or t < clock_end + 40)
        cell, phase = divmod(t - start_ns, BIT_NS)
        clock = selected and t < clock_end and phase >= BIT_NS // 2
        # The command phase is intentionally ignored on the response lane.
        flash = response[cell - 32] if selected and 32 <= cell < 64 else 1
        mosi = command[cell] if selected and 0 <= cell < 32 else 0
        yield Sample(t, int(t >= 0), int(not selected), int(clock), mosi,
                     flash, 1 if break_return else flash,
                     int(marker_ns is not None and t >= marker_ns))


def fixtures():
    return {
        "normal": list(simulate()),
        "return-disagreement": list(simulate(break_return=True, marker_ns=None)),
        "unexpected-prefix": list(simulate(payload=b"\xff" * 4, marker_ns=None)),
        "wrong-address": list(simulate(request=b"\x03\x00\x20\x00", marker_ns=None)),
        "no-selection": list(simulate(select=False, marker_ns=None)),
        "short-capture": list(simulate(end_ns=8_000, marker_ns=None)),
        "short-closed-transfer": list(simulate(clock_count=40, marker_ns=None)),
        "missing-transaction-end": list(simulate(keep_selected=True, marker_ns=None)),
        "missing-samples": [row for row in simulate() if row.time_ns != 6_200],
        "no-loader-mark": list(simulate(marker_ns=None)),
        "loader-mark-outside-window": list(simulate(marker_ns=14_200, end_ns=15_000)),
        "early-loader-mark": list(simulate(marker_ns=9_000)),
    }


def load_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        if tuple(next(reader, ())) != COLUMN_NAMES:
            raise ValueError(f"expected columns: {', '.join(COLUMN_NAMES)}")
        result = []
        for line, row in enumerate(reader, start=2):
            if len(row) != len(COLUMN_NAMES) or any(s not in ("0", "1") for s in row[1:]):
                raise ValueError(f"invalid signal sample on line {line}")
            try:
                result.append(Sample(int(row[0]), *(int(s) for s in row[1:])))
            except ValueError as error:
                raise ValueError(f"invalid time in ns on line {line}") from error
        return result


def export_fixtures(folder, data):
    folder.mkdir(parents=True, exist_ok=True)
    for name, samples in data.items():
        with (folder / f"{name}.csv").open("x", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(COLUMN_NAMES)
            writer.writerows(
                tuple(getattr(row, name) for name in COLUMN_NAMES) for row in samples
            )


def self_test(data):
    # These expectations come from the documented cases, not from the decoder.
    expected = {
        "normal": "LOADER_MARKER_OBSERVED",
        "return-disagreement": "RETURN_PATH_DISAGREEMENT",
        "unexpected-prefix": "PREFIX_MISMATCH_AT_BOTH_POINTS",
        "wrong-address": "REQUEST_MISMATCH",
        "no-selection": "NO_SELECTION_OBSERVED",
        "short-capture": "CAPTURE_WINDOW_INCOMPLETE",
        "short-closed-transfer": "UNEXPECTED_CLOCK_COUNT",
        "missing-transaction-end": "TRANSACTION_END_UNOBSERVED",
        "missing-samples": "CAPTURE_SAMPLING_INVALID",
        "no-loader-mark": "LOADER_MARKER_NOT_OBSERVED",
        "loader-mark-outside-window": "LOADER_MARKER_NOT_OBSERVED",
        "early-loader-mark": "LOADER_MARKER_ORDER_UNVERIFIED",
    }
    for name, status in expected.items():
        result = diagnose(data[name])
        if result.status != status:
            raise SystemExit(f"{name}: expected {status}, got {result.status}")
        print(f"{name}: {status}")
    normal = Result("LOADER_MARKER_OBSERVED", b"\x03\x00\x10\x00", b"BOOT", b"BOOT", 11_800)
    if diagnose(data["normal"]) != normal:
        raise SystemExit("normal capture did not match independently specified bytes and time")
    broken = diagnose(data["return-disagreement"])
    if broken.soc != b"\xff\xff\xff\xff" or broken.flash != b"BOOT":
        raise SystemExit("the two data probes did not decode to the expected distinct bytes")
    print(f"{len(expected)} synthetic cases matched the expected result")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--capture", type=Path, help="analyze one known-format CSV")
    mode.add_argument("--write-fixtures", type=Path, help="create synthetic CSV files in a new directory")
    args = parser.parse_args()
    if args.capture is not None:
        try:
            result = diagnose(load_csv(args.capture))
        except (OSError, ValueError) as error:
            parser.exit(2, f"{error}\n")
        print(result.status)
        for name, value in (("request", result.request), ("flash", result.flash), ("soc", result.soc)):
            if value:
                print(f"{name}: {value.hex(' ')}")
        if result.marker_ns is not None:
            print(f"loader marker: {result.marker_ns} ns")
    elif args.write_fixtures is not None:
        if args.write_fixtures.exists():
            parser.error("choose a new directory so existing captures remain intact")
        export_fixtures(args.write_fixtures, fixtures())
    else:
        self_test(fixtures())


if __name__ == "__main__":
    main()
