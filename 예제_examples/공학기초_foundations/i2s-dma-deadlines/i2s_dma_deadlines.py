"""Deterministic receive-ring model; one tick is one stereo PCM frame."""

import struct
from collections import deque
from dataclasses import dataclass


RATE = 48_000
HALF_FRAMES = 128
STEREO = struct.Struct("<ii")  # Two little-endian, signed 32-bit containers.


@dataclass(frozen=True)
class Notice:
    sequence: int
    half_frames: int

    @property
    def half(self) -> int:
        return self.sequence % 2

    @property
    def flag(self) -> str:
        return ("HT", "TC")[self.half]

    @property
    def completed_at(self) -> int:
        return (self.sequence + 1) * self.half_frames

    @property
    def reuse_at(self) -> int:
        return self.completed_at + self.half_frames


class ReceiveRing:
    def __init__(self, half_frames: int = HALF_FRAMES):
        if half_frames <= 0:
            raise ValueError("half_frames must be positive")
        self.half_frames = half_frames
        self.tick = 0
        self._half_bytes = half_frames * STEREO.size
        self._ram = bytearray(2 * self._half_bytes)

    def advance_to(self, target: int) -> list[Notice]:
        """Advance frame writes up to, but excluding, the requested tick."""
        if target < self.tick:
            raise ValueError("the receiver cannot go back in time")
        notices = []
        while self.tick < target:
            sequence, offset = divmod(self.tick, self.half_frames)
            marker = ((self.tick % 0x7FFFFF) + 1) << 8
            address = (sequence % 2) * self._half_bytes + offset * STEREO.size
            STEREO.pack_into(self._ram, address, marker, -marker)
            self.tick += 1
            if self.tick % self.half_frames == 0:
                notices.append(Notice(sequence, self.half_frames))
        return notices

    def borrow_unsafe(self, notice: Notice) -> memoryview:
        """Demonstrate an alias only. The old event cannot pin the DMA half."""
        if notice.half_frames != self.half_frames or notice.completed_at > self.tick:
            raise ValueError("notice does not describe a completed half")
        start = notice.half * self._half_bytes
        return memoryview(self._ram)[start:start + self._half_bytes].toreadonly()


@dataclass(frozen=True)
class Block:
    sequence: int
    data: bytes


class OwnedReceiver:
    def __init__(self, queue_blocks: int, copy_budget: int = 0):
        if queue_blocks <= 0 or copy_budget < 0:
            raise ValueError("capacity must be positive and copy budget nonnegative")
        self.queue_blocks = queue_blocks
        self.copy_budget = copy_budget
        self.blocks: deque[Block] = deque()
        self.next_sequence = 0
        self.missing_notices = 0
        self.old_notices = 0
        self.reuse_misses = 0
        self.queue_drops = 0
        self.copied = 0

    def on_notice(self, ring: ReceiveRing, notice: Notice) -> bool:
        if notice.half_frames != ring.half_frames or ring.tick < notice.completed_at:
            raise ValueError("notice does not describe a completed half")
        if notice.sequence < self.next_sequence:
            self.old_notices += 1
            return False
        self.missing_notices += notice.sequence - self.next_sequence
        self.next_sequence = notice.sequence + 1
        if ring.tick + self.copy_budget >= notice.reuse_at:
            self.reuse_misses += 1
            return False
        if len(self.blocks) == self.queue_blocks:
            self.queue_drops += 1
            return False
        self.blocks.append(Block(notice.sequence, bytes(ring.borrow_unsafe(notice))))
        self.copied += 1
        return True


def frame_ids(data: bytes | memoryview) -> list[int]:
    """Read the left-channel fixture marker, which encodes the frame index."""
    return [(left >> 8) - 1 for left, _right in STEREO.iter_unpack(data)]


def demo() -> None:
    ring = ReceiveRing()
    owned = OwnedReceiver(queue_blocks=2)
    late = OwnedReceiver(queue_blocks=1)
    size = HALF_FRAMES
    print(f"{RATE} frames/s; {size} frames per half; {1000 * size / RATE:.3f} ms per half")
    (a0,) = ring.advance_to(size)
    alias = ring.borrow_unsafe(a0)
    owned.on_notice(ring, a0)
    print(f"HT seq={a0.sequence}: t={a0.completed_at}, reuse_at={a0.reuse_at}, bytes={len(alias)}")
    (b0,) = ring.advance_to(2 * size)
    owned.on_notice(ring, b0)
    late.on_notice(ring, a0)
    print(f"TC seq={b0.sequence}: A first/last={frame_ids(alias)[0]}/{frame_ids(alias)[-1]}; "
          f"late copies dropped={late.reuse_misses}")
    ring.advance_to(2 * size + 3)
    print(f"after 3 new writes: old A alias begins {frame_ids(alias)[:6]}")
    (a1,) = ring.advance_to(3 * size)
    owned.on_notice(ring, a1)
    aliased = frame_ids(alias)
    safe = frame_ids(owned.blocks[0].data)
    print(f"HT seq={a1.sequence}: old A alias={aliased[0]}..{aliased[-1]}, "
          f"owned A={safe[0]}..{safe[-1]}")
    print(f"worker queue: copied={owned.copied}, queue_drops={owned.queue_drops}, "
          f"missing_notices={owned.missing_notices}")


if __name__ == "__main__":
    demo()
