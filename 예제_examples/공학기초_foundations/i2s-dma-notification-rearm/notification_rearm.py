"""Deterministic handoff from an I²S DMA completion poller to an IRQ wait."""

import argparse
import csv
import sys
from dataclasses import astuple, dataclass


@dataclass(frozen=True)
class Policy:
    recheck: bool = False
    replay_on_arm: bool = False
    drop_pending_on_wait: bool = False


POLICIES = {
    "arm-only": Policy(),
    "arm-recheck": Policy(recheck=True),
    "recheck-drop-pending": Policy(recheck=True, drop_pending_on_wait=True),
    "arm-replay": Policy(replay_on_arm=True),
}

PLACES = (
    "drain",
    "check empty",
    "arm notifications",
    "recheck",
    "prepare wait",
)
FIRST_BLOCK = 1000
NEW_BLOCKS = (1128, 1256)


@dataclass(frozen=True)
class Event:
    tick: int
    action: str
    produced: int
    consumed: int
    waiting: int
    irq_enabled: bool
    pending_irq: bool
    poll_requested: bool
    sleeping: bool
    assertions: int
    delivered: tuple[int, ...]


def run(policy: Policy, *, publish_after: str = "check empty",
        blocks: tuple[int, ...] = NEW_BLOCKS) -> list[Event]:
    """Run one handoff with the new publication placed among the CPU's steps."""
    if publish_after not in PLACES:
        raise ValueError("publication must occur before the worker is dispatched")
    actions = ["drain", "check empty", "arm notifications", "recheck", "prepare wait", "dispatch"]
    actions.insert(actions.index(publish_after) + 1, "DMA publishes")

    completed = [FIRST_BLOCK]
    delivered: list[int] = []
    irq_enabled = pending = poll_requested = sleeping = False
    assertions = 0
    trace = []

    for tick, action in enumerate(actions):
        waiting = len(completed) > len(delivered)
        if action == "drain":
            delivered.extend(completed)
        elif action == "check empty":
            poll_requested = waiting
        elif action == "DMA publishes":
            completed.extend(blocks)
            if blocks and irq_enabled and not pending:
                pending = True
                assertions += 1
        elif action == "arm notifications" and not poll_requested:
            irq_enabled = True
            if policy.replay_on_arm and waiting:
                pending = True
                assertions += 1
        elif action == "recheck" and irq_enabled and policy.recheck:
            poll_requested = waiting
        elif action == "prepare wait" and not poll_requested:
            if policy.drop_pending_on_wait:
                pending = False
            sleeping = not pending
        elif action == "dispatch" and (poll_requested or pending):
            delivered.extend(completed[len(delivered):])
            pending = poll_requested = sleeping = False

        trace.append(Event(tick, action, len(completed), len(delivered),
                           len(completed) - len(delivered), irq_enabled, pending,
                           poll_requested, sleeping, assertions, tuple(delivered)))

    return trace


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--after", choices=PLACES, default="check empty",
                        help="CPU action after which DMA publishes the new blocks")
    parser.add_argument("--csv", action="store_true", help="print every trace event")
    args = parser.parse_args()
    if args.csv:
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(("mode", *Event.__dataclass_fields__))
        for name, policy in POLICIES.items():
            writer.writerows((name, *astuple(event)) for event in run(policy, publish_after=args.after))
        return

    print(f"DMA publishes after: {args.after}")
    print("policy                 | IRQ assertions | still waiting | delivered")
    for name, policy in POLICIES.items():
        end = run(policy, publish_after=args.after)[-1]
        print(f"{name:22} | {end.assertions:14} | {end.waiting:13} | {end.delivered}")


if __name__ == "__main__":
    main()
