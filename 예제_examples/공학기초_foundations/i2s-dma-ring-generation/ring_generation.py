"""Deterministic, in-order I²S RX completion-ring model."""

import argparse
import csv
import sys
from dataclasses import astuple, dataclass
from enum import Enum


FRAMES_PER_BUFFER = 128
RX_DEPTH = 3


class Mode(Enum):
    DONE_ONLY = "done"
    GENERATION = "generation"
    PHASE = "phase"


def phase(generation: int) -> int:
    return 1 - generation % 2


@dataclass(frozen=True)
class Completion:
    generation: int
    first_frame_id: int


def ready(entry: Completion | None, expected_generation: int, mode: Mode) -> bool:
    if entry is None:
        return False
    if mode is Mode.DONE_ONLY:
        return True
    if mode is Mode.PHASE:
        return phase(entry.generation) == phase(expected_generation)
    return entry.generation == expected_generation


class ReceiveRing:
    """Submit and complete in sequence; keep completion records after polling."""

    def __init__(self, depth: int, mode: Mode) -> None:
        if depth < 1:
            raise ValueError("depth must be positive")
        self.mode = mode
        self.slots: list[Completion | None] = [None] * depth
        self.submitted = 0
        self.published = 0
        self.head = 0

    def submit(self) -> bool:
        depth = len(self.slots)
        if self.submitted - min(self.head, self.published) >= depth:
            return False
        self.submitted += 1
        return True

    def complete(self, first_frame_id: int) -> None:
        if self.published == self.submitted:
            raise RuntimeError("no submitted transfer to complete")
        gen, index = divmod(self.published, len(self.slots))
        self.slots[index] = Completion(gen, first_frame_id)
        self.published += 1

    def poll(self) -> Completion | None:
        if self.head >= self.submitted:
            return None
        gen, index = divmod(self.head, len(self.slots))
        entry = self.slots[index]
        if not ready(entry, gen, self.mode):
            return None
        self.head += 1
        return entry


@dataclass(frozen=True)
class Event:
    tick: int
    action: str
    head_before: int
    head_after: int
    target_index: int
    expected_generation: int
    slot0_done: bool
    slot0_generation: int | None
    slot0_first_frame_id: int | None
    returned_first_frame_id: int | None


def run_case(mode: Mode) -> list[Event]:
    ring = ReceiveRing(RX_DEPTH, mode)
    trace = []

    def step(action: str, first_frame_id: int = 0) -> None:
        head_before = ring.head
        gen, index = divmod(head_before, len(ring.slots))
        result = None
        if action == "submit":
            if not ring.submit():
                raise RuntimeError("test schedule filled the ring")
        elif action == "complete":
            ring.complete(first_frame_id)
        elif action == "poll":
            result = ring.poll()
        else:
            raise ValueError(action)
        slot0 = ring.slots[0]
        trace.append(Event(len(trace), action, head_before, ring.head, index, gen,
                           slot0 is not None, slot0.generation if slot0 else None,
                           slot0.first_frame_id if slot0 else None,
                           result.first_frame_id if result else None))

    for sequence in range(RX_DEPTH):
        step("submit")
        step("complete", 1000 + sequence * FRAMES_PER_BUFFER)
        step("poll")
    step("submit")
    step("poll")
    step("complete", 1000 + RX_DEPTH * FRAMES_PER_BUFFER)
    step("poll")
    return trace


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", action="store_true", help="print the full event trace")
    args = parser.parse_args()
    if args.csv:
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(("mode", *Event.__dataclass_fields__))
        for mode in Mode:
            writer.writerows((mode.value, *astuple(event)) for event in run_case(mode))
        return

    print("reader       | poll before new completion | poll after new completion")
    for mode in Mode:
        early, late = [e for e in run_case(mode) if e.action == "poll"][-2:]
        print(f"{mode.value:12} | {str(early.returned_first_frame_id):26} "
              f"| {late.returned_first_frame_id}")


if __name__ == "__main__":
    main()
