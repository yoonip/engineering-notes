"""Distinguish stale CPU cache lines from overwritten I2S receive memory."""

import sys
from dataclasses import dataclass
from pathlib import Path

# Reuse exactly the DMA writes and sample markers from the preceding exercise.
sys.path.insert(0, str(Path(__file__).resolve().parent.with_name("i2s-dma-deadlines")))
from i2s_dma_deadlines import HALF_FRAMES, RATE, ReceiveRing, frame_ids


LINE_BYTES = 32
EXPECTED_START = 2 * HALF_FRAMES
COMPLETED_AT = 3 * HALF_FRAMES
REUSE_AT = 4 * HALF_FRAMES


class ReadCache:
    """A clean, noncoherent CPU read cache over a line-aligned DMA half."""

    def __init__(self, backing: memoryview, line_bytes: int = LINE_BYTES):
        if line_bytes <= 0 or len(backing) % line_bytes:
            raise ValueError("the DMA half must contain whole cache lines")
        self.backing = backing
        self.line_bytes = line_bytes
        self.lines: dict[int, bytes] = {}

    def _line_starts(self, start: int, size: int | None) -> range:
        end = len(self.backing) if size is None else start + size
        if not 0 <= start <= end <= len(self.backing):
            raise ValueError("cache range is outside the DMA half")
        if start % self.line_bytes or end % self.line_bytes:
            raise ValueError("the range must start and end on cache line boundaries")
        return range(start, end, self.line_bytes)

    def read(self, start: int = 0, size: int | None = None) -> bytes:
        chunks = []
        for line in self._line_starts(start, size):
            if line not in self.lines:
                self.lines[line] = bytes(self.backing[line:line + self.line_bytes])
            chunks.append(self.lines[line])
        return b"".join(chunks)

    def invalidate(self, start: int = 0, size: int | None = None) -> None:
        for line in self._line_starts(start, size):
            self.lines.pop(line, None)


@dataclass(frozen=True)
class Snapshot:
    tick: int
    expected: tuple[int, ...]
    cpu_before: tuple[int, ...]
    ram: tuple[int, ...]
    cpu_after: tuple[int, ...]

    @property
    def within_read_window(self) -> bool:
        return COMPLETED_AT <= self.tick < REUSE_AT


def observe(tick: int, *, prime: str = "older") -> Snapshot:
    """Take an instrumented stop at one tick; nothing writes during the comparison."""
    if not COMPLETED_AT <= tick <= REUSE_AT + HALF_FRAMES:
        raise ValueError("the snapshot must follow completion and end within one reuse")
    if prime not in ("older", "requested", "cold"):
        raise ValueError("prime must be older, requested or cold")

    ring = ReceiveRing()
    (initial,) = ring.advance_to(HALF_FRAMES)
    backing = ring.borrow_unsafe(initial)
    cache = ReadCache(backing)
    if prime == "older":
        cache.read()

    notices = ring.advance_to(COMPLETED_AT)
    requested = notices[-1]
    if prime == "requested":
        cache.read()
    ring.advance_to(tick)

    expected = tuple(range(EXPECTED_START, EXPECTED_START + HALF_FRAMES))
    cpu_before = tuple(frame_ids(cache.read()))
    ram = tuple(frame_ids(ring.borrow_unsafe(requested)))
    cache.invalidate()
    cpu_after = tuple(frame_ids(cache.read()))
    return Snapshot(tick, expected, cpu_before, ram, cpu_after)


def mismatch(left: tuple[int, ...], right: tuple[int, ...]) -> int:
    return sum(a != b for a, b in zip(left, right, strict=True))


def demo() -> None:
    print(f"Half = {HALF_FRAMES} frames at {RATE} Hz; earliest reuse = {REUSE_AT}")
    for tick, prime in [
        (400, "older"), (400, "cold"), (512, "requested"), (515, "requested"),
        (515, "older"), (640, "cold"),
    ]:
        record = observe(tick, prime=prime)
        before = mismatch(record.cpu_before, record.expected)
        ram = mismatch(record.ram, record.expected)
        after = mismatch(record.cpu_after, record.expected)
        state = "readable" if record.within_read_window else "expired"
        print(f"t={tick} {prime:9s} {state:8s} "
              f"wrong(before/ram/after)={before}/{ram}/{after} "
              f"first4(after)={list(record.cpu_after[:4])}")


if __name__ == "__main__":
    demo()
