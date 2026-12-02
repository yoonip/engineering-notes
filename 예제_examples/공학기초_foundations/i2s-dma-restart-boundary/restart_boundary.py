"""Host model for two independent races when restarting a DMA receive queue."""

import argparse
import csv
import sys
from dataclasses import astuple, dataclass


RING_DEPTH = 3


@dataclass(frozen=True)
class Token:
    epoch: int
    sequence: int

    @property
    def slot(self) -> int:
        return self.sequence % RING_DEPTH


OLD_NOTICE = Token(7, 0)
NEW_REQUEST = Token(8, 0)
OLD_NOTICE_FRAME = 7000
OLD_WRITE_FRAME = 7128
NEW_FRAME = 8000


@dataclass(frozen=True)
class Policy:
    check_token: bool
    stop_before_reuse: bool


POLICIES = {
    "slot-only": Policy(False, False),
    "token-only": Policy(True, False),
    "stop-only": Policy(False, True),
    "stop-and-token": Policy(True, True),
}

TAIL = ("old work", "new DMA", "old pending write", "new work")


class Mailbox:
    """Single-threaded model of a completion decision and queue state change."""

    def __init__(self, active: Token) -> None:
        self.active: Token | None = active

    def retire(self) -> None:
        self.active = None

    def open(self, token: Token) -> None:
        if self.active is not None:
            raise RuntimeError("a request is already active")
        self.active = token

    def take(self, token: Token, frame: int, *, check_token: bool) -> tuple[str, int | None]:
        if self.active is None or token.slot != self.active.slot:
            return "no matching slot", None
        if check_token and token != self.active:
            return "stale token", None
        self.active = None
        return "accepted", frame


@dataclass(frozen=True)
class Event:
    tick: int
    action: str
    active_epoch: int | None
    old_dma_stopped: bool
    dma_buffer_first_frame: int | None
    decision: str | None
    returned_frame: int | None


def run(policy: Policy, suffix: tuple[str, ...] = TAIL) -> list[Event]:
    if len(suffix) != len(TAIL) or set(suffix) != set(TAIL):
        raise ValueError("suffix must visit each pending event once")
    if suffix.index("new DMA") > suffix.index("new work"):
        raise ValueError("current DMA must publish before its worker runs")

    mailbox = Mailbox(OLD_NOTICE)
    stopped = False
    buffer_frame = None
    trace = []
    actions = ("old work queued", "close admission", "stop boundary", "reuse buffer", *suffix)

    for tick, action in enumerate(actions):
        decision, returned = None, None
        if action == "close admission":
            mailbox.retire()
        elif action == "stop boundary":
            stopped = policy.stop_before_reuse
        elif action == "reuse buffer":
            mailbox.open(NEW_REQUEST)
        elif action == "old work":
            decision, returned = mailbox.take(OLD_NOTICE, OLD_NOTICE_FRAME,
                                              check_token=policy.check_token)
        elif action == "new DMA":
            buffer_frame = NEW_FRAME
        elif action == "old pending write":
            if not stopped:
                buffer_frame = OLD_WRITE_FRAME
        elif action == "new work":
            if buffer_frame is None:
                raise RuntimeError("current DMA has not filled the buffer")
            decision, returned = mailbox.take(NEW_REQUEST, buffer_frame,
                                              check_token=policy.check_token)
        active_epoch = mailbox.active.epoch if mailbox.active else None
        trace.append(Event(tick, action, active_epoch, stopped, buffer_frame,
                           decision, returned))

    return trace


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", action="store_true", help="print the per-event trace")
    args = parser.parse_args()
    if args.csv:
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(("policy", *Event.__dataclass_fields__))
        for label, policy in POLICIES.items():
            writer.writerows((label, *astuple(event)) for event in run(policy))
        return

    print("mode           | old callback result | new callback result | buffer at end")
    for label, policy in POLICIES.items():
        events = {event.action: event for event in run(policy)}
        old, new = events["old work"], events["new work"]
        print(f"{label:14} | {str(old.returned_frame):19} | {str(new.returned_frame):19} "
              f"| {new.dma_buffer_first_frame}")


if __name__ == "__main__":
    main()
