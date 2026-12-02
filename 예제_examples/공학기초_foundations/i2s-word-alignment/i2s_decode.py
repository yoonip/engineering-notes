"""Decode fixed-width stereo I2S from WS/SD sampled on each BCLK rising edge."""

import argparse
import csv
from collections.abc import Iterable, Sequence
from pathlib import Path


type Sample = tuple[int, int]  # Word-select level, serial-data level.
type Frame = tuple[int, int]  # Signed left and right PCM samples.


def decode_signed(samples: Sequence[Sample]) -> int:
    value = 0
    for _, data in samples:
        value = (value << 1) | data
    width = len(samples)
    if value & (1 << (width - 1)):
        return value - (1 << width)
    return value


def decode_frames(
    samples: Sequence[Sample], *, slot_bits: int = 32, word_bits: int = 24,
    msb_delay: int = 1,
) -> list[Frame]:
    """Return only stereo pairs bracketed by observed WS transitions."""
    if not 1 <= word_bits <= slot_bits or msb_delay not in (0, 1):
        raise ValueError("expected 1 <= word_bits <= slot_bits and delay 0 or 1")
    if any(ws not in (0, 1) or sd not in (0, 1) for ws, sd in samples):
        raise ValueError("WS and SD must be 0 or 1 on every captured edge")

    transitions = [
        index for index in range(1, len(samples))
        if samples[index - 1][0] != samples[index][0]
    ]
    frames = []
    pending_left = None
    for edge, next_edge in zip(transitions, transitions[1:]):
        distance = next_edge - edge
        if distance != slot_bits:
            raise ValueError(f"edge {edge}: {distance} clocks in slot, expected {slot_bits}")
        start = edge + msb_delay
        value = decode_signed(samples[start:start + word_bits])
        if samples[edge][0] == 0:
            pending_left = value
        elif pending_left is not None:
            frames.append((pending_left, value))
            pending_left = None
    return frames


def example_capture(
    words: Iterable[int], *, slot_bits: int = 32, word_bits: int = 24,
    padding: int = 0,
) -> list[Sample]:
    """Create known I2S input with the transition on the previous slot's final bit."""
    capture = [(1, 0), (0, 0)]
    channel = 0
    mask = (1 << word_bits) - 1
    for word in words:
        capture.extend(
            (channel, (word & mask) >> bit & 1) for bit in reversed(range(word_bits))
        )
        capture.extend((channel, padding) for _ in range(slot_bits - word_bits))
        channel ^= 1
        capture[-1] = (channel, capture[-1][1])
    return capture


def read_capture(path: Path) -> list[Sample]:
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != ["edge", "ws", "sd"]:
            raise ValueError("expected CSV header edge,ws,sd")
        previous = None
        capture = []
        for row in reader:
            edge = int(row["edge"])
            if previous is not None and edge != previous + 1:
                raise ValueError(f"edge {edge}: capture edge numbers must be consecutive")
            capture.append((int(row["ws"]), int(row["sd"])))
            previous = edge
    return capture


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path, nargs="?", help="CSV with edge,ws,sd columns")
    parser.add_argument("--slot-bits", type=int, default=32)
    parser.add_argument("--word-bits", type=int, default=24)
    parser.add_argument("--left-justified", action="store_true")
    args = parser.parse_args()
    options = {"slot_bits": args.slot_bits, "word_bits": args.word_bits}
    if not 1 <= args.word_bits <= args.slot_bits:
        parser.error("expected 1 <= word_bits <= slot_bits")
    try:
        if args.capture is None:
            scale = 1 << (args.word_bits - 1)
            samples = example_capture((scale - 1, -scale, -1, 0), **options)
        else:
            samples = read_capture(args.capture)
        frames = decode_frames(samples, **options, msb_delay=0 if args.left_justified else 1)
    except (OSError, TypeError, ValueError) as error:
        parser.error(str(error))
    if not frames:
        parser.error("no complete stereo pair bordered by WS transitions")
    print("frame,left,right")
    for index, (left, right) in enumerate(frames):
        print(f"{index},{left},{right}")


if __name__ == "__main__":
    main()
