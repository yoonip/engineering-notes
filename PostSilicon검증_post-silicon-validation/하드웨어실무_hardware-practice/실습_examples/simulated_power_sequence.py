"""Synthetic scope-capture checks for a fictional board power-up sequence."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Sample:
    time_us: int
    core_mv: int
    io_mv: int
    pg_mv: int
    reset_n_mv: int


CORE_MV = 950
IO_MV = 1700
LOGIC_HIGH_MV = 1200
HOLD_US = 20
RAIL_GAP_US = 20
RESET_DELAY_US = 20
RESET_DEADLINE_US = 160
CAPTURE_END_US = 200
MAX_SAMPLE_GAP_US = 10


def first_stable(samples, voltage_field, threshold_mv):
    start = None
    for sample in samples:
        if getattr(sample, voltage_field) < threshold_mv:
            start = None
        elif start is None:
            start = sample.time_us
        elif sample.time_us - start >= HOLD_US:
            return sample.time_us
    return None


def first_high(samples, voltage_field):
    for sample in samples:
        if getattr(sample, voltage_field) >= LOGIC_HIGH_MV:
            return sample.time_us
    return None


def fell_after(samples, voltage_field, threshold_mv, after_us):
    return any(
        sample.time_us > after_us and getattr(sample, voltage_field) < threshold_mv
        for sample in samples
    )


def check(samples):
    times = [sample.time_us for sample in samples]
    if not times or times[0] > -20 or 0 not in times or CAPTURE_END_US not in times:
        return "INCONCLUSIVE_CAPTURE_WINDOW"
    if any(not 0 < b - a <= MAX_SAMPLE_GAP_US for a, b in zip(times, times[1:])):
        return "INCONCLUSIVE_SAMPLE_GAP"
    baseline = [sample for sample in samples if -20 <= sample.time_us <= 0]
    if any(
        sample.core_mv >= CORE_MV or sample.io_mv >= IO_MV
        or sample.pg_mv >= LOGIC_HIGH_MV or sample.reset_n_mv >= LOGIC_HIGH_MV
        for sample in baseline
    ):
        return "INCONCLUSIVE_INITIAL_STATE"

    after = [sample for sample in samples if 0 <= sample.time_us <= CAPTURE_END_US]
    core = first_stable(after, "core_mv", CORE_MV)
    io = first_stable(after, "io_mv", IO_MV)
    pg = first_high(after, "pg_mv")
    reset = first_high(after, "reset_n_mv")

    if core is None or io is None:
        return "FAIL_RAIL_NOT_STABLE"
    if io - core < RAIL_GAP_US:
        return "FAIL_RAIL_ORDER"
    if pg is None or pg < io:
        return "FAIL_POWER_GOOD"
    if reset is None or reset > RESET_DEADLINE_US:
        return "FAIL_RESET_DEADLINE"
    if reset - pg < RESET_DELAY_US:
        return "FAIL_EARLY_RESET"

    for field, threshold, event in (
        ("core_mv", CORE_MV, core),
        ("io_mv", IO_MV, io),
        ("pg_mv", LOGIC_HIGH_MV, pg),
        ("reset_n_mv", LOGIC_HIGH_MV, reset),
    ):
        if fell_after(after, field, threshold, event):
            return "FAIL_DROPPED_" + field.upper()
    return "PASS"


def fixture(
    core_on=40, io_on=70, pg_on=100, reset_on=130, *, end=200, overrides=None,
):
    overrides = {} if overrides is None else overrides
    signals = (
        ("core_mv", core_on, 1000),
        ("io_mv", io_on, 1800),
        ("pg_mv", pg_on, 1800),
        ("reset_n_mv", reset_on, 1800),
    )
    return [
        Sample(t, *(
            overrides.get((t, name), high_mv if t >= start_us else 0)
            for name, start_us, high_mv in signals
        ))
        for t in range(-20, end + 1, 10)
    ]


def main():
    cases = {
        "nominal": (fixture(), "PASS"),
        "exact_order_and_release_delay": (
            fixture(io_on=60, pg_on=80, reset_on=100), "PASS",
        ),
        "exact_reset_deadline": (fixture(reset_on=160), "PASS"),
        "unqualified_early_io_pulse": (
            fixture(overrides={(50, "io_mv"): 1800}), "PASS",
        ),
        "io_starts_too_soon": (fixture(io_on=50), "FAIL_RAIL_ORDER"),
        "pg_rises_before_io_qualified": (fixture(pg_on=80), "FAIL_POWER_GOOD"),
        "reset_release_too_soon": (fixture(reset_on=110), "FAIL_EARLY_RESET"),
        "reset_release_too_late": (fixture(reset_on=170), "FAIL_RESET_DEADLINE"),
        "reset_missing_in_complete_capture": (fixture(reset_on=210), "FAIL_RESET_DEADLINE"),
        "rail_never_qualifies": (fixture(io_on=190), "FAIL_RAIL_NOT_STABLE"),
        "sampled_core_droop": (
            fixture(overrides={(140, "core_mv"): 930}), "FAIL_DROPPED_CORE_MV",
        ),
        "sampled_pg_dropout": (
            fixture(overrides={(150, "pg_mv"): 0}), "FAIL_DROPPED_PG_MV",
        ),
        "sampled_reset_reassertion": (
            fixture(overrides={(160, "reset_n_mv"): 0}), "FAIL_DROPPED_RESET_N_MV",
        ),
        "capture_ends_before_deadline": (
            fixture(end=150), "INCONCLUSIVE_CAPTURE_WINDOW",
        ),
        "missing_interior_sample": (
            [sample for sample in fixture() if sample.time_us != 100],
            "INCONCLUSIVE_SAMPLE_GAP",
        ),
        "duplicate_timestamp": (
            fixture()[:2] + fixture()[1:], "INCONCLUSIVE_SAMPLE_GAP",
        ),
        "no_cold_start_baseline": (
            fixture(core_on=-20), "INCONCLUSIVE_INITIAL_STATE",
        ),
    }
    for name, (samples, expected) in cases.items():
        actual = check(samples)
        if actual != expected:
            raise SystemExit(f"{name}: expected {expected}, got {actual}")
        print(f"{name}: {actual}")
    print(f"{len(cases)} cases matched the expected result")


if __name__ == "__main__":
    main()
