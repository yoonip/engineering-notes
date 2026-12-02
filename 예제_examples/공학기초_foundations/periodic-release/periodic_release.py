"""Discrete-time teaching model for periodic releases and deadline policies."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Job:
    release: int
    dispatch: int
    finish: int | None
    deadline: int
    outcome: str


def relative_starts(period, work):
    """The worker waits a full period after each completion."""
    start = 0
    starts = []
    for duration in work:
        starts.append(start)
        start += duration + period
    return starts


def absolute_jobs(period, limit, work, delays, policy):
    """Use a fixed release grid and a single non-preemptive worker."""
    if period <= 0 or limit <= 0 or any(duration <= 0 for duration in work):
        raise ValueError("period, deadline, and each duration must be positive")
    if len(work) != len(delays) or any(delay < 0 for delay in delays):
        raise ValueError("supply one nonnegative wake delay per job")
    if policy not in {"fifo", "skip_expired", "latest_only"}:
        raise ValueError("unknown overrun policy")

    index = available = 0
    results = []
    while index < len(work):
        release = index * period
        dispatch = max(available, release + delays[index])
        if policy == "latest_only":
            while index + 1 < len(work) and (index + 1) * period <= dispatch:
                results.append(Job(release, dispatch, None, release + limit, "coalesced"))
                index += 1
                release = index * period

        deadline = release + limit
        # Wake delay belongs to the selected job, even when an older job was coalesced.
        dispatch = max(dispatch, release + delays[index])
        if policy == "skip_expired" and dispatch >= deadline:
            results.append(Job(release, dispatch, None, deadline, "skipped"))
            available = dispatch
        else:
            finish = dispatch + work[index]
            outcome = "on_time" if finish <= deadline else "late"
            results.append(Job(release, dispatch, finish, deadline, outcome))
            available = finish
        index += 1
    return results


def tick_order(now, target, modulus):
    """Compare two stamps only when the true separation is below half a cycle."""
    if modulus < 2 or modulus & (modulus - 1):
        raise ValueError("the counter modulus must be a power of two")
    distance = (now - target) % modulus
    half = modulus // 2
    if distance == half:
        raise ValueError("two tick stamps exactly half a cycle apart have no unique order")
    if distance == 0:
        return "at"
    return "after" if distance < half else "before"


def check(label, actual, expected):
    if actual != expected:
        raise RuntimeError(f"{label}: expected {expected}, got {actual}")
    print(f"{label}: {actual}")


def main():
    check("relative starts", relative_starts(10, (3, 3, 3)), [0, 13, 26])
    rows = absolute_jobs(10, 8, (3, 3, 3), (0, 0, 0), "fifo")
    check("absolute starts", [job.dispatch for job in rows], [0, 10, 20])
    check(
        "absolute with wake delay",
        absolute_jobs(10, 8, (3, 3, 3), (0, 7, 0), "fifo"),
        [Job(0, 0, 3, 8, "on_time"), Job(10, 17, 20, 18, "late"), Job(20, 20, 23, 28, "on_time")],
    )
    burden, no_delays = (24, 2, 3, 2), (0, 0, 0, 0)
    check(
        "FIFO backlog",
        absolute_jobs(10, 8, burden, no_delays, "fifo"),
        [Job(0, 0, 24, 8, "late"), Job(10, 24, 26, 18, "late"),
         Job(20, 26, 29, 28, "late"), Job(30, 30, 32, 38, "on_time")],
    )
    check(
        "skip expired",
        absolute_jobs(10, 8, burden, no_delays, "skip_expired"),
        [Job(0, 0, 24, 8, "late"), Job(10, 24, None, 18, "skipped"),
         Job(20, 24, 27, 28, "on_time"), Job(30, 30, 32, 38, "on_time")],
    )
    check(
        "keep latest, including a still-live job",
        absolute_jobs(10, 30, burden, no_delays, "latest_only"),
        [Job(0, 0, 24, 30, "on_time"), Job(10, 24, None, 40, "coalesced"),
         Job(20, 24, 27, 50, "on_time"), Job(30, 30, 32, 60, "on_time")],
    )
    check(
        "at deadline boundary",
        absolute_jobs(10, 8, (8, 1), (0, 8), "skip_expired"),
        [Job(0, 0, 8, 8, "on_time"), Job(10, 18, None, 18, "skipped")],
    )
    check(
        "wrap order (253, 4, 5)",
        [tick_order(now, 4, 256) for now in (253, 4, 5)],
        ["before", "at", "after"],
    )
    try:
        tick_order(132, 4, 256)
    except ValueError:
        print("half-cycle ambiguity: rejected")
    else:
        raise RuntimeError("half-cycle ambiguity was accepted")
    print("PASS 9/9 independent cases")


if __name__ == "__main__":
    main()
