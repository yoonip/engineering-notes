"""Read-only cache scheduler with a FIFO input and line-based miss entries."""

from collections import deque
from dataclasses import dataclass
from itertools import pairwise
from typing import Iterable, Mapping


LINE_BYTES = 64


@dataclass(frozen=True)
class Request:
    issued_at: int
    tag: str
    address: int


@dataclass
class Miss:
    ready_at: int
    waiting: list[Request]


@dataclass(frozen=True)
class Lookup:
    cycle: int
    tag: str
    result: str


@dataclass(frozen=True)
class Response:
    cycle: int
    tag: str
    value: int


@dataclass(frozen=True)
class Result:
    lookups: list[Lookup]
    responses: list[Response]
    fetches: list[tuple[int, int]]
    peak_entries: int


def simulate(
    requests: Iterable[Request],
    memory: Mapping[int, bytes],
    resident: Iterable[int] = (),
    *,
    blocking: bool = False,
    entries: int = 2,
    targets_per_entry: int = 4,
    fill_latency: int = 6,
) -> Result:
    """Finish fills first, then attempt one FIFO request in each cycle."""
    if min(entries, targets_per_entry, fill_latency) < 1:
        raise ValueError("capacities and fill latency must be positive")
    arrivals = deque(requests)
    if any(r.issued_at < 0 or r.address < 0 for r in arrivals):
        raise ValueError("issue cycles and addresses must be nonnegative")
    if any(a.issued_at > b.issued_at for a, b in pairwise(arrivals)):
        raise ValueError("issue cycles must be nondecreasing")
    if len({r.tag for r in arrivals}) != len(arrivals):
        raise ValueError("request tags must be unique")
    if any(line % LINE_BYTES != 0 or len(data) != LINE_BYTES for line, data in memory.items()):
        raise ValueError("memory lines must be aligned and contain exactly 64 bytes")
    if any(r.address // LINE_BYTES * LINE_BYTES not in memory for r in arrivals):
        raise ValueError("request must address a line in memory")
    resident = tuple(resident)
    if any(line not in memory for line in resident):
        raise ValueError("resident lines must be loaded from memory")
    cached = {line: memory[line] for line in resident}

    pending: deque[Request] = deque()
    outstanding: dict[int, Miss] = {}
    lookups: list[Lookup] = []
    responses: list[Response] = []
    fetches: list[tuple[int, int]] = []
    peak_entries = cycle = 0

    while arrivals or pending or outstanding:
        for line, miss in tuple(outstanding.items()):
            if miss.ready_at == cycle:
                cached[line] = memory[line]
                for waiting in miss.waiting:
                    responses.append(Response(cycle, waiting.tag, cached[line][waiting.address - line]))
                del outstanding[line]

        while arrivals and arrivals[0].issued_at <= cycle:
            pending.append(arrivals.popleft())
        if not pending:
            cycle += 1
            continue

        request = pending[0]
        line = request.address // LINE_BYTES * LINE_BYTES
        if blocking and outstanding:
            outcome = "blocked"
        elif line in cached:
            responses.append(Response(cycle + 1, request.tag, cached[line][request.address - line]))
            outcome = "hit"
        elif line in outstanding:
            miss = outstanding[line]
            if len(miss.waiting) == targets_per_entry:
                outcome = "target-full"
            else:
                miss.waiting.append(request)
                outcome = "merge"
        elif len(outstanding) == entries:
            outcome = "entry-full"
        else:
            outstanding[line] = Miss(cycle + fill_latency, [request])
            fetches.append((cycle, line))
            peak_entries = max(peak_entries, len(outstanding))
            outcome = "miss"
        lookups.append(Lookup(cycle, request.tag, outcome))
        if outcome in {"hit", "merge", "miss"}:
            pending.popleft()
        cycle += 1

    responses.sort(key=lambda item: item.cycle)
    return Result(lookups, responses, fetches, peak_entries)


def fixture() -> tuple[list[Request], dict[int, bytes], tuple[int, ...]]:
    requests = [
        Request(0, "A0", 0x1000),
        Request(1, "B0", 0x2000),
        Request(2, "A1", 0x1008),
        Request(3, "H", 0x3004),
        Request(4, "C", 0x4000),
    ]
    bases = (0x1000, 0x2000, 0x3000, 0x4000)
    memory = {line: bytes(range(offset, offset + LINE_BYTES))
              for line, offset in zip(bases, (0, 64, 128, 192))}
    return requests, memory, (0x3000,)


def main() -> None:
    requests, memory, resident = fixture()
    for title, blocking, entries in (("blocking", True, 1), ("nonblocking", False, 2)):
        result = simulate(requests, memory, resident, blocking=blocking, entries=entries)
        print(f"\n{title}: {len(result.fetches)} fetches, peak {result.peak_entries} entries")
        print("lookups:", " ".join(f"{x.cycle}:{x.tag}/{x.result}" for x in result.lookups))
        print("responses:", " ".join(f"{x.cycle}:{x.tag}=0x{x.value:02x}" for x in result.responses))
        print("fetch starts:", " ".join(f"{cycle}:0x{line:04x}" for cycle, line in result.fetches))


if __name__ == "__main__":
    main()
