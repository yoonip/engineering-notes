"""Compare two storage layouts using the repository's SECDED codec."""

import sys
from dataclasses import dataclass
from pathlib import Path


# Use the original repository codec so both layouts share the same decoder.
CODEC_DIR = Path(__file__).resolve().parents[2] / "실무검증_practical-validation" / "ecc_secded"
sys.path.insert(0, str(CODEC_DIR))
from codec import Decoded, decode, encode


CODEWORD_BITS = 13
PAYLOAD = (0x00, 0xA5, 0x3C, 0xFF)


def placement(word_count: int, *, interleaved: bool) -> tuple[tuple[int, int], ...]:
    """Map a physical cell to (logical word index, bit index)."""
    if type(word_count) is not int or word_count < 1:
        raise ValueError("word_count must be positive")
    if interleaved:
        return tuple((word, bit) for bit in range(CODEWORD_BITS) for word in range(word_count))
    return tuple((word, bit) for word in range(word_count) for bit in range(CODEWORD_BITS))


@dataclass(frozen=True)
class Result:
    flips: tuple[int, ...]
    decoded: tuple[Decoded, ...]


def simulate(payload: tuple[int, ...], cells: tuple[int, ...], *, interleaved: bool) -> Result:
    mapping = placement(len(payload), interleaved=interleaved)
    if any(type(cell) is not int or not 0 <= cell < len(mapping) for cell in cells):
        raise ValueError("a cell is outside the modeled row")
    if len(set(cells)) != len(cells):
        raise ValueError("each flipped cell must appear once")

    words = [encode(data) for data in payload]
    stored = [(words[word] >> bit) & 1 for word, bit in mapping]
    flips = [0] * len(payload)
    for cell in cells:
        stored[cell] ^= 1
        word, _ = mapping[cell]
        flips[word] += 1

    received = [0] * len(payload)
    for value, (word, bit) in zip(stored, mapping):
        received[word] |= value << bit
    return Result(tuple(flips), tuple(decode(word) for word in received))


def burst(payload: tuple[int, ...], start: int, width: int, *, interleaved: bool) -> Result:
    if (type(start) is not int or type(width) is not int or width <= 0
            or start < 0 or start + width > CODEWORD_BITS * len(payload)):
        raise ValueError("the burst must lie inside the modeled row")
    return simulate(payload, tuple(range(start, start + width)), interleaved=interleaved)


def show(result: Result) -> str:
    statuses = "/".join(item.status for item in result.decoded)
    data = " ".join(f"{item.data:02X}" if item.data is not None else "--"
                    for item in result.decoded)
    return f"flips={result.flips} statuses={statuses} data={data}"


def main() -> None:
    for start, width in ((11, 4), (11, 5), (11, 8)):
        print(f"cells {start}..{start + width - 1}")
        for label, interleaved in (("consecutive", False), ("interleaved", True)):
            print(f"  {label:11} {show(burst(PAYLOAD, start, width, interleaved=interleaved))}")
    spaced = simulate(PAYLOAD, (1, 5), interleaved=True)
    print(f"interleaved cells 1 and 5: {show(spaced)}")


if __name__ == "__main__":
    main()
