"""Frequency response and added-delay budget for a one-pole feedback loop."""

import cmath
import math


CROSSOVER_HZ = 20.0
GAIN = 2.0
TIME_CONSTANT_S = math.sqrt(3.0) / (math.tau * CROSSOVER_HZ)
TARGET_DEG = 45.0


def loop_response(frequency_hz: float, delay_s: float) -> complex:
    """Complex open-loop response along the imaginary axis."""
    s = 1j * math.tau * frequency_hz
    return GAIN * cmath.exp(-s * delay_s) / (1 + TIME_CONSTANT_S * s)


def crossover_hz() -> float:
    return math.sqrt(GAIN * GAIN - 1.0) / (math.tau * TIME_CONSTANT_S)


def loop_phase_deg(frequency_hz: float, delay_s: float) -> float:
    """Continuous phase from DC, with no wrapping at ±180 degrees."""
    pole_phase = -math.degrees(math.atan(math.tau * frequency_hz * TIME_CONSTANT_S))
    return pole_phase - 360.0 * frequency_hz * delay_s


def phase_margin_deg(delay_s: float) -> float:
    return 180.0 + loop_phase_deg(crossover_hz(), delay_s)


def delay_budget_s(target_deg: float) -> float:
    """Signed delay headroom relative to a specified phase margin."""
    return (phase_margin_deg(0.0) - target_deg) / (360.0 * crossover_hz())


def main() -> None:
    print(f"Loop gain crossover: {crossover_hz():.3f} Hz")
    print(f"Added-delay budget for 45 degrees: {1000 * delay_budget_s(TARGET_DEG):.5f} ms")
    print(f"Marginal boundary: {1000 * delay_budget_s(0.0):.5f} ms")
    print("delay [ms]  phase at crossover [deg]  remaining phase margin [deg]")
    for delay_ms in (0.0, 4.0, 9.0, 12.0, 17.0):
        delay_s = delay_ms / 1000
        print(f"{delay_ms:10.1f}  {loop_phase_deg(crossover_hz(), delay_s):24.3f}"
              f"  {phase_margin_deg(delay_s):28.3f}")


if __name__ == "__main__":
    main()
