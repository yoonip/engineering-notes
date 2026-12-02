"""Deterministic model of disjoint writes and an explicit read set."""

from dataclasses import dataclass, field


class SerializationFailure(RuntimeError):
    """A simulated conflict. The SQLSTATE mirrors PostgreSQL's documented code."""

    sqlstate = "40001"


@dataclass(frozen=True)
class Row:
    on_duty: bool
    version: int


@dataclass
class Schedule:
    rows: dict[str, Row] = field(
        default_factory=lambda: {"A": Row(True, 0), "B": Row(True, 0)}
    )

    def begin(self, *, validate_reads: bool) -> "Transaction":
        return Transaction(self, self.rows.copy(), validate_reads)

    def coverage(self) -> int:
        return sum(row.on_duty for row in self.rows.values())


@dataclass
class Transaction:
    schedule: Schedule
    snapshot: dict[str, Row]
    validate_reads: bool
    read_rows: set[str] = field(default_factory=set, init=False)
    pending: dict[str, bool] = field(default_factory=dict, init=False)
    closed: bool = field(default=False, init=False)

    def request_leave(self, person: str) -> tuple[int, bool]:
        """Return the coverage seen by the request and whether a write was staged."""
        self._ensure_open()
        self.read_rows.update(self.snapshot)
        coverage = sum(
            self.pending.get(name, row.on_duty)
            for name, row in self.snapshot.items()
        )
        on_duty = self.pending.get(person, self.snapshot[person].on_duty)
        if coverage >= 2 and on_duty:
            self.pending[person] = False
            return coverage, True
        return coverage, False

    def commit(self) -> None:
        self._ensure_open()
        rows_to_check = set(self.pending)
        if self.validate_reads:
            rows_to_check.update(self.read_rows)

        try:
            for name in sorted(rows_to_check):
                if self.schedule.rows[name].version != self.snapshot[name].version:
                    raise SerializationFailure(f"row {name} changed after the snapshot")

            for name, on_duty in self.pending.items():
                version = self.schedule.rows[name].version
                self.schedule.rows[name] = Row(on_duty, version + 1)
        finally:
            self.pending.clear()
            self.closed = True

    def _ensure_open(self) -> None:
        if self.closed:
            raise RuntimeError("transaction is closed")


def demo(validate_reads: bool) -> None:
    schedule = Schedule()
    first = schedule.begin(validate_reads=validate_reads)
    second = schedule.begin(validate_reads=validate_reads)
    name = "CHECK READ VERSIONS" if validate_reads else "SNAPSHOT ISOLATION"
    print(f"[{name}]")
    for transaction, person in ((first, "A"), (second, "B")):
        seen, staged = transaction.request_leave(person)
        print(f"{person}: read coverage={seen}, staged={staged}")

    first.commit()
    print(f"A: COMMIT, coverage={schedule.coverage()}")
    try:
        second.commit()
        print(f"B: COMMIT, coverage={schedule.coverage()}")
    except SerializationFailure as error:
        print(f"B: simulated {error.sqlstate} ({error}), coverage={schedule.coverage()}")
        retry = schedule.begin(validate_reads=validate_reads)
        seen, staged = retry.request_leave("B")
        retry.commit()
        print(f"B retry: read coverage={seen}, staged={staged}, coverage={schedule.coverage()}")


if __name__ == "__main__":
    demo(validate_reads=False)
    demo(validate_reads=True)
