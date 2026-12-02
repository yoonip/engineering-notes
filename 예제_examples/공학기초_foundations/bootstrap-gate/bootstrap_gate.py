"""Calculate illustrative high-side bootstrap droop and recharge offline."""

from argparse import ArgumentParser
from dataclasses import dataclass
from math import exp, isclose


DRIVE_V = 10.0
DIODE_DROP_V = 0.45
CHARGE_OHMS = 4.0
GATE_CHARGE_C = 32e-9
BIAS_A = 0.5e-3
PERIOD_S = 5e-6
UNAVAILABLE_S = 0.25e-6
UVLO_RISE_V = 8.2
UVLO_FALL_V = 7.7
BOOT_TARGET_V = 8.5
CYCLES = 100


@dataclass(frozen=True)
class Case:
    duty: float
    capacitance_f: float = 220e-9
    switch_during_charge_v: float = 0.1
    precharge_s: float | None = None


CASES = {
    "regular": Case(0.60),
    "short_refresh": Case(0.93),
    "uvlo_crossing": Case(0.94),
    "cold_start": Case(0.60, precharge_s=2e-6),
    "large_cap_start": Case(0.60, capacitance_f=470e-9, precharge_s=2e-6),
    "held_up_at_start": Case(0.60, switch_during_charge_v=3.0, precharge_s=2e-6),
}


@dataclass(frozen=True)
class Result:
    refresh_s: float
    start_v: float
    lowest_commanded_end_v: float | None
    examined_cycles: int
    status: str


def run(case: Case) -> Result:
    high_s = PERIOD_S * case.duty
    refresh_s = max(0.0, PERIOD_S - high_s - UNAVAILABLE_S)
    ceiling_v = DRIVE_V - DIODE_DROP_V - case.switch_during_charge_v
    time_constant_s = CHARGE_OHMS * case.capacitance_f
    if case.precharge_s is None:
        start_v = ceiling_v
    else:
        start_v = ceiling_v * (1 - exp(-case.precharge_s / time_constant_s))
    if start_v < UVLO_RISE_V:
        return Result(refresh_s, start_v, None, 0, "STARTUP_UNDER_UVLO")

    boot_v = start_v
    droop_v = (GATE_CHARGE_C + BIAS_A * high_s) / case.capacitance_f
    decay = exp(-refresh_s / time_constant_s)
    lowest_v = start_v
    for cycle in range(1, CYCLES + 1):
        end_v = boot_v - droop_v
        lowest_v = min(lowest_v, end_v)
        if end_v < UVLO_FALL_V:
            return Result(refresh_s, start_v, lowest_v, cycle, "FALL_UVLO_CROSSED")
        boot_v = ceiling_v - (ceiling_v - end_v) * decay

    status = "BOOT_TARGET_MET" if lowest_v >= BOOT_TARGET_V else "LOW_GATE_MARGIN"
    return Result(refresh_s, start_v, lowest_v, CYCLES, status)


def verify() -> None:
    expected = {
        "regular": "BOOT_TARGET_MET",
        "short_refresh": "LOW_GATE_MARGIN",
        "uvlo_crossing": "FALL_UVLO_CROSSED",
        "cold_start": "LOW_GATE_MARGIN",
        "large_cap_start": "STARTUP_UNDER_UVLO",
        "held_up_at_start": "STARTUP_UNDER_UVLO",
    }
    for name, status in expected.items():
        result = run(CASES[name])
        if result.status != status:
            raise AssertionError((name, status, result))

    # Closed-form steady state for the 60% case, independent of step count.
    expected_end_v = 9.45 - (33.5 / 220) / (1 - exp(-1.75 / 0.88))
    regular = run(CASES["regular"])
    if not isclose(regular.lowest_commanded_end_v, expected_end_v, abs_tol=1e-9):
        raise AssertionError(regular)
    if not isclose(regular.refresh_s, 1.75e-6, abs_tol=1e-12):
        raise AssertionError(regular)

    # With no refresh at 95%, voltage is a simple arithmetic progression.
    no_refresh = Case(0.95)
    result = run(no_refresh)
    single_drop_v = (32 + 0.5 * 4.75) / 220
    expected_cycle = 1 + int((9.45 - 7.7) / single_drop_v)
    if not isclose(result.refresh_s, 0.0, abs_tol=1e-15):
        raise AssertionError(result)
    if result.examined_cycles != expected_cycle or result.status != "FALL_UVLO_CROSSED":
        raise AssertionError(result)
    if not isclose(result.lowest_commanded_end_v, 9.45 - expected_cycle * single_drop_v):
        raise AssertionError(result)
    print("PASS 6 cases, closed-form steady state, and no-refresh boundary")


def main() -> None:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", help="check known outcomes")
    args = parser.parse_args()

    for name, case in CASES.items():
        result = run(case)
        lowest_v = result.lowest_commanded_end_v
        lowest = "n/a" if lowest_v is None else f"{lowest_v:.3f} V"
        print(
            f"{name}: refresh={result.refresh_s * 1e6:.2f} us, "
            f"start={result.start_v:.3f} V, "
            f"min_commanded_end={lowest}, cycles={result.examined_cycles} "
            f"-> {result.status}"
        )
    if args.verify:
        verify()


if __name__ == "__main__":
    main()
