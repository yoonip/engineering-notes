"""Fixed-priority response-time analysis and an independent one-job trace."""

from dataclasses import dataclass
from itertools import product
from collections.abc import Iterator


@dataclass(frozen=True)
class Interferer:
    name: str
    period: int
    execution: int

    def __post_init__(self) -> None:
        if not 0 < self.execution <= self.period:
            raise ValueError("require 0 < execution <= period")


@dataclass(frozen=True)
class Tick:
    time: int
    released: tuple[str, ...]
    running: str
    target_left: int
    lock_left: int


HIGHER = (Interferer("H1", 5, 1), Interferer("H2", 7, 2))
TARGET_EXECUTION = 4
TARGET_PERIOD = 14
DEADLINE = 12


def response_steps(
    execution: int, blocking: int, higher: tuple[Interferer, ...], limit: int
) -> tuple[int, ...]:
    """Stop at a fixed point or at the first candidate that exceeds limit."""
    if execution < 1 or blocking < 0 or limit < 1:
        raise ValueError("need positive execution and limit, and nonnegative blocking")
    base = execution + blocking
    steps = [base]
    while steps[-1] <= limit:
        window = steps[-1]
        updated = base + sum(
            ((window + task.period - 1) // task.period) * task.execution
            for task in higher
        )
        steps.append(updated)
        if updated == window:
            break
    return tuple(steps)


def simulate(
    execution: int,
    blocking: int,
    higher: tuple[Interferer, ...],
    offsets: tuple[int, ...],
    horizon: int,
) -> tuple[Tick, ...]:
    """Start one target at t=0 with an optional existing lock owner.

    Every returned row covers [time, time + 1). Interferers are ordered from
    highest to lowest priority. There is no pre-t=0 work from higher tasks.
    """
    if execution < 1 or blocking < 0 or horizon < 1:
        raise ValueError("need positive execution and horizon, and nonnegative blocking")
    if len(offsets) != len(higher) or any(
        not 0 <= offset < task.period for task, offset in zip(higher, offsets)
    ):
        raise ValueError("provide one offset in [0, period) per higher task")

    pending = [0] * len(higher)
    trace = []
    for time in range(horizon):
        released = []
        for i, (task, offset) in enumerate(zip(higher, offsets)):
            if time >= offset and (time - offset) % task.period == 0:
                pending[i] += task.execution
                released.append(task.name)

        highest_ready = next((i for i, remaining in enumerate(pending) if remaining), None)
        if highest_ready is not None:
            running = higher[highest_ready].name
            pending[highest_ready] -= 1
        elif blocking:
            running = "L-lock"
            blocking -= 1
        else:
            running = "Target"
            execution -= 1

        trace.append(Tick(time, tuple(released), running, execution, blocking))
        if execution == 0:
            break
    return tuple(trace)


def phase_sweep(blocking: int) -> Iterator[tuple[tuple[int, ...], int | None]]:
    for offsets in product(*(range(task.period) for task in HIGHER)):
        trace = simulate(TARGET_EXECUTION, blocking, HIGHER, offsets, TARGET_PERIOD)
        final = trace[-1]
        yield offsets, final.time + 1 if final.target_left == 0 else None


def main() -> None:
    for blocking in (2, 1, 0):
        steps = response_steps(TARGET_EXECUTION, blocking, HIGHER, TARGET_PERIOD)
        trace = simulate(TARGET_EXECUTION, blocking, HIGHER, (0, 0), TARGET_PERIOD)
        outcomes = [response for _, response in phase_sweep(blocking)]
        misses = sum(response is None or response > DEADLINE for response in outcomes)
        remaining = trace[-1].target_left
        completion = None if remaining else trace[-1].time + 1
        print(f"B={blocking} iterations={steps} synchronous finish={completion} "
              f"offsets past deadline={misses}/{len(outcomes)}")
        print("  " + " ".join(f"{row.time}={row.running}" for row in trace))


if __name__ == "__main__":
    main()
