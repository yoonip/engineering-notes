"""Model leaf translation maintenance using symbolic pages and frame names."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Entry:
    page: str
    asid: int | None  # None denotes a global mapping.


@dataclass(frozen=True)
class Scope:
    page: str | None  # None denotes all virtual pages.
    asid: int | None  # None denotes all address spaces, including global entries.

    def covers(self, entry: Entry) -> bool:
        return ((self.page is None or self.page == entry.page)
                and (self.asid is None or self.asid == entry.asid))


class Machine:
    """Flat page-table metadata and one leaf cache for each simulated hart."""

    def __init__(self, harts: int, mappings: dict[Entry, str]) -> None:
        self.mappings = mappings.copy()
        self.caches: list[dict[Entry, str]] = [{} for _ in range(harts)]

    def translate(self, hart: int, page: str, asid: int) -> str:
        cache = self.caches[hart]
        candidates = (Entry(page, asid), Entry(page, None))
        for key in candidates:
            if key in cache:
                return cache[key]
        for key in candidates:
            if key in self.mappings:
                cache[key] = self.mappings[key]
                return cache[key]
        raise KeyError((page, asid))

    def publish_remap(self, entry: Entry, new_label: str) -> str:
        """Represent a page-table update that is already visible to every hart."""
        previous = self.mappings[entry]
        self.mappings[entry] = new_label
        return previous

    def invalidate(self, hart: int, scope: Scope) -> None:
        cache = self.caches[hart]
        self.caches[hart] = {
            entry: label for entry, label in cache.items() if not scope.covers(entry)
        }

    def cached_by(self, label: str) -> tuple[int, ...]:
        """Test observation only: real software does not scan per-hart TLB entries."""
        return tuple(hart for hart, cache in enumerate(self.caches) if label in cache.values())


class Shootdown:
    """Track request and acknowledgement for one already-published update."""

    def __init__(self, machine: Machine, scope: Scope, targets: set[int]) -> None:
        self.machine = machine
        self.scope = scope
        self.awaiting = targets.copy()
        self.flushed: set[int] = set()

    def flush(self, hart: int) -> None:
        if hart not in self.awaiting or hart in self.flushed:
            raise RuntimeError("unexpected or duplicate invalidation")
        self.machine.invalidate(hart, self.scope)
        self.flushed.add(hart)

    def acknowledge(self, hart: int) -> None:
        if hart not in self.awaiting or hart not in self.flushed:
            raise RuntimeError("acknowledgement requires a matching local invalidation")
        self.awaiting.remove(hart)

    @property
    def complete(self) -> bool:
        return not self.awaiting


def inspect_retirement(machine: Machine, shootdown: Shootdown, old_label: str) -> bool:
    """Check both the completion rule and independent model invariants."""
    if not shootdown.complete:
        return False
    if old_label in machine.mappings.values() or machine.cached_by(old_label):
        raise RuntimeError("completed batch still has a reference to the retired label")
    return True


def main() -> None:
    view = Entry("view", 7)
    machine = Machine(2, {view: "old-frame", Entry("view", 9): "other-space"})
    for hart in (0, 1):
        machine.translate(hart, "view", 7)
        machine.translate(hart, "view", 9)
    old_label = machine.publish_remap(view, "new-frame")
    shootdown = Shootdown(machine, Scope("view", 7), {0, 1})

    def show(stage: str) -> None:
        stale = machine.cached_by(old_label)
        reusable = inspect_retirement(machine, shootdown, old_label)
        print(f"{stage:17s} remaining={sorted(shootdown.awaiting)}"
              f" stale={list(stale)} reusable={reusable}")

    show("published")
    shootdown.flush(0)
    shootdown.acknowledge(0)
    show("local ack")
    shootdown.flush(1)
    show("remote flush")
    shootdown.acknowledge(1)
    show("remote ack")
    print("new translations:", [machine.translate(h, "view", 7) for h in (0, 1)])
    print("unrelated ASID:", [machine.translate(h, "view", 9) for h in (0, 1)])


if __name__ == "__main__":
    main()
