"""A deterministic I2S RX model with separate descriptor and payload visibility."""

import argparse
import csv
import sys
from collections import Counter
from dataclasses import astuple, dataclass
from itertools import permutations


FIELDS = ("address", "length", "own")
EARLY_OWN = ("own", "length", "address")
DATA_FIRST = ("address", "length", "own")
OLD_FRAMES = 64
NEW_FRAMES = 128
NEW_FIRST = 1000


@dataclass(frozen=True)
class Snapshot:
    tick: int
    event: str
    descriptor_address: str
    descriptor_frames: int
    dma_owns: bool
    latched: tuple[str, int] | None
    written: int
    ram_a_first: int
    ram_b_first: int
    ram_a_changed: int
    ram_b_changed: int
    cpu_b_read: int | None


def visibility_orders(*, barrier: bool) -> list[tuple[str, ...]]:
    """Enumerate the model orders for three distinct descriptor stores."""
    return [order for order in permutations(FIELDS) if not barrier or order[-1] == "own"]


def run(order: tuple[str, ...], *, barrier: bool, sync_payload: bool) -> list[Snapshot]:
    """Follow device-visible stores, a DMA descriptor read, and completion."""
    if len(order) != len(FIELDS) or set(order) != set(FIELDS):
        raise ValueError("the order must contain address, length and own exactly once")
    if barrier and order[-1] != "own":
        raise ValueError("publication before data stores violates the barrier contract")

    # The CPU issues address=B, length=128, OWN=1 in program order.
    # Only the sequence of their visibility to the device is varied.
    address, frames, dma_owns = "A", OLD_FRAMES, False
    latched = None
    written = 0
    ram = {"A": [10] * NEW_FRAMES, "B": [20] * NEW_FRAMES}
    cpu_b_cache = ram["B"].copy()
    trace = []

    def record(event: str, cpu_b: int | None = None) -> None:
        trace.append(Snapshot(len(trace), event, address, frames, dma_owns, latched,
                              written, ram["A"][0], ram["B"][0],
                              sum(frame != 10 for frame in ram["A"]),
                              sum(frame != 20 for frame in ram["B"]), cpu_b))

    record("initial")
    record("stage CPU stores and barrier" if barrier else "stage CPU stores")
    for field in order:
        if field == "address":
            address = "B"
        elif field == "length":
            frames = NEW_FRAMES
        else:
            dma_owns = True
            latched = (address, frames)
        record(f"{field} visible")

    target, written = latched
    ram[target][:written] = range(NEW_FIRST, NEW_FIRST + written)
    record("DMA writes PCM")
    dma_owns = False
    record("DMA returns ownership")

    if sync_payload:
        cpu_b_cache = ram["B"].copy()
    record("CPU syncs and reads B" if sync_payload else "CPU reads cached B", cpu_b_cache[0])
    return trace


SCENARIOS = (
    ("early-own/no-sync", EARLY_OWN, False, False),
    ("early-own/sync", EARLY_OWN, False, True),
    ("ordered/no-sync", DATA_FIRST, True, False),
    ("ordered/sync", DATA_FIRST, True, True),
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", action="store_true", help="emit every event of the four cases")
    args = parser.parse_args()
    if args.csv:
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(("case", *Snapshot.__dataclass_fields__))
        for name, order, barrier, sync in SCENARIOS:
            for event in run(order, barrier=barrier, sync_payload=sync):
                writer.writerow((name, *astuple(event)))
        return
    for name, order, barrier, sync in SCENARIOS:
        snapshot = run(order, barrier=barrier, sync_payload=sync)[-1]
        print(f"{name:18s} latched={snapshot.latched[0]}/{snapshot.written} "
              f"RAM A={snapshot.ram_a_first:4d} RAM B={snapshot.ram_b_first:4d} "
              f"CPU B={snapshot.cpu_b_read:4d}")
    for barrier in (False, True):
        counts = Counter(
            run(order, barrier=barrier, sync_payload=True)[-1].latched
            for order in visibility_orders(barrier=barrier)
        )
        print(f"barrier={barrier}: {sorted(counts.items())}")


if __name__ == "__main__":
    main()
