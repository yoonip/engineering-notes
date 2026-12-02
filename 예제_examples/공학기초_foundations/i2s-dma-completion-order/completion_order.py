"""Deterministic receive completion model for one coherent DMA descriptor."""

import argparse
import csv
import sys
from dataclasses import astuple, dataclass


FRAME_BYTES = 8
CAPACITY_FRAMES = 128
OLD_COUNT = 512
CURRENT_FRAMES = 112
OLD_ID = 20
FIRST_NEW = 1000


def frame_count(actual_bytes: int, capacity: int) -> int:
    if capacity < 0 or capacity % FRAME_BYTES:
        raise ValueError("capacity must contain whole stereo frames")
    if not 0 <= actual_bytes <= capacity or actual_bytes % FRAME_BYTES:
        raise ValueError("actual length must fit the buffer and contain whole stereo frames")
    return actual_bytes // FRAME_BYTES


@dataclass(frozen=True)
class Observation:
    length_bytes: int
    frames: tuple[int, ...]


@dataclass(frozen=True)
class Event:
    tick: int
    name: str
    done: bool
    length_visible: int
    ram_first: int
    cpu_length_bytes: int | None
    cpu_first: int | None


def run(*, read_barrier: bool, sync: bool, early_done: bool = False,
        frames: int = CURRENT_FRAMES) -> tuple[list[Event], Observation]:
    """Simulate deliberately selected observations, rather than CPU instructions."""
    count = frame_count(frames * FRAME_BYTES, CAPACITY_FRAMES * FRAME_BYTES)
    ram = [OLD_ID] * CAPACITY_FRAMES
    cached_payload = tuple(ram)
    visible_length = OLD_COUNT
    early_length = None
    done = False
    observation = None
    trace = []

    sequence = ("initial", "CPU may read length early", "DMA writes PCM", "length visible",
                "DONE visible", "CPU consumes")
    if early_done:
        sequence = ("initial", "CPU may read length early", "DONE visible", "CPU consumes",
                    "DMA writes PCM", "length visible")

    for tick, event in enumerate(sequence):
        if event == "CPU may read length early" and not read_barrier:
            early_length = visible_length
        elif event == "DMA writes PCM":
            ram[:count] = range(FIRST_NEW, FIRST_NEW + count)
        elif event == "length visible":
            visible_length = count * FRAME_BYTES
        elif event == "DONE visible":
            done = True
        elif event == "CPU consumes":
            if not done:
                raise RuntimeError("completion has not been observed")
            length = visible_length if early_length is None else early_length
            valid_frames = frame_count(length, CAPACITY_FRAMES * FRAME_BYTES)
            if sync:
                cached_payload = tuple(ram)
            observation = Observation(length, cached_payload[:valid_frames])

        trace.append(Event(tick, event, done, visible_length, ram[0],
                           observation.length_bytes if observation else None,
                           observation.frames[0] if observation and observation.frames else None))
    assert observation is not None
    return trace, observation


CASES = (
    ("old-length", False, True, False),
    ("old-pcm", True, False, False),
    ("correct", True, True, False),
    ("early-done", True, True, True),
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", action="store_true", help="print event trace")
    args = parser.parse_args()
    writer = csv.writer(sys.stdout, lineterminator="\n") if args.csv else None
    if writer:
        writer.writerow(("case", *Event.__dataclass_fields__))
    for name, barrier, sync, fault in CASES:
        trace, result = run(read_barrier=barrier, sync=sync, early_done=fault)
        if writer:
            for event in trace:
                writer.writerow((name, *astuple(event)))
        else:
            print(f"{name:11} length={result.length_bytes:3} bytes "
                  f"frames={len(result.frames):3} first={result.frames[0]:4} "
                  f"last={result.frames[-1]:4}")


if __name__ == "__main__":
    main()
