"""Convert raw Type K thermocouple differential voltage using NIST ITS-90."""

import argparse
import math

# NIST Monograph 175, Table 7.3.1. The coefficients produce microvolts.
NEGATIVE_COEFFICIENTS_UV = (
    0.0, 3.9450128025e1, 2.3622373598e-2, -3.2858906784e-4,
    -4.9904828777e-6, -6.7509059173e-8, -5.7410327428e-10,
    -3.1088872894e-12, -1.0451609365e-14, -1.9889266878e-17,
    -1.6322697486e-20,
)
NONNEGATIVE_COEFFICIENTS_UV = (
    -1.7600413686e1, 3.8921204975e1, 1.8558770032e-2,
    -9.9457592874e-5, 3.1840945719e-7, -5.6072844889e-10,
    5.6075059059e-13, -3.2020720003e-16, 9.7151147152e-20,
    -1.2104721275e-23,
)
MIN_C = -200.0
MAX_C = 1372.0


def horner(x: float, coefficients: tuple[float, ...]) -> float:
    total = 0.0
    for coefficient in reversed(coefficients):
        total = total * x + coefficient
    return total


def reference_mv(temperature_c: float) -> float:
    """Type K EMF in mV relative to a 0 °C reference junction."""
    if not MIN_C <= temperature_c <= MAX_C:
        raise ValueError(f"temperature must be within {MIN_C:g}..{MAX_C:g} °C")
    if temperature_c <= 0:
        voltage_uv = horner(temperature_c, NEGATIVE_COEFFICIENTS_UV)
    else:
        voltage_uv = horner(temperature_c, NONNEGATIVE_COEFFICIENTS_UV)
        voltage_uv += 118.5976 * math.exp(-1.183432e-4 * (temperature_c - 126.9686)**2)
    return voltage_uv / 1_000.0


def reference_c(voltage_mv: float) -> float:
    """Invert the monotone reference relation on the lab's temperature interval."""
    if not math.isfinite(voltage_mv):
        raise ValueError("voltage must be finite")
    lo, hi = MIN_C, MAX_C
    low_mv, high_mv = reference_mv(lo), reference_mv(hi)
    # Allow floating-point cancellation at a mathematically exact endpoint.
    if math.isclose(voltage_mv, low_mv, rel_tol=0.0, abs_tol=1e-12):
        return lo
    if math.isclose(voltage_mv, high_mv, rel_tol=0.0, abs_tol=1e-12):
        return hi
    if not low_mv < voltage_mv < high_mv:
        raise ValueError(f"compensated voltage must be within {low_mv:g}..{high_mv:g} mV")
    if voltage_mv == 0.0:
        return 0.0
    while hi - lo > 1e-7:
        mid = (lo + hi) / 2.0
        if reference_mv(mid) < voltage_mv:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def compensate_c(measured_mv: float, terminal_c: float) -> float:
    return reference_c(measured_mv + reference_mv(terminal_c))


def demo() -> None:
    print("Fixed measurement junction = 100 °C (synthetic model)")
    print("Terminal °C | Input mV  | CJC °C | No CJC °C | Fixed 25 °C | Add temperatures")
    for terminal_c in (0.0, 25.0, 50.0):
        measured_mv = reference_mv(100.0) - reference_mv(terminal_c)
        uncompensated = reference_c(measured_mv)
        print(
            f"{terminal_c:11.0f} | {measured_mv:9.6f} | "
            f"{compensate_c(measured_mv, terminal_c):6.2f} | {uncompensated:9.2f} | "
            f"{compensate_c(measured_mv, 25.0):11.2f} | {uncompensated + terminal_c:16.2f}"
        )
    print("Table-derived input = -1.778 mV, terminal = 25 °C: "
          f"{compensate_c(-1.778, 25.0):.2f} °C")
    raw_mv = reference_mv(100.0) - reference_mv(45.0)
    print("Terminal = 45 °C, sensor reports 50 °C: "
          f"{compensate_c(raw_mv, 50.0):.2f} °C")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mv", type=float, help="raw thermocouple voltage in millivolts")
    parser.add_argument("--terminal-c", type=float, help="terminal temperature in Celsius")
    args = parser.parse_args()
    if args.mv is None and args.terminal_c is None:
        demo()
        return
    if args.mv is None or args.terminal_c is None:
        parser.error("--mv and --terminal-c must be supplied together")
    try:
        print(f"{compensate_c(args.mv, args.terminal_c):.3f} °C")
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
