import cmath
import math
import unittest

from delay_margin import (
    crossover_hz, delay_budget_s, loop_phase_deg, loop_response, phase_margin_deg,
)


def winding_for_example(delay_s: float) -> int:
    """Independent complex-plane check using the example's literal parameters."""
    t = math.sqrt(3) / (40 * math.pi)
    accumulated_angle = 0.0
    previous = 1 + 0j
    for tick in range(-4000, 4001):
        s = 1j * 2 * math.pi * (tick / 20)
        point = 1 + 2 * cmath.exp(-s * delay_s) / (1 + t * s)
        accumulated_angle += cmath.phase(point / previous)
        previous = point
    accumulated_angle += cmath.phase(1 / previous)
    return round(accumulated_angle / (2 * math.pi))


class DelayMarginTests(unittest.TestCase):
    def test_numeric_gain_crossover_is_fixed_by_all_pass_delay(self):
        for delay_s in (0.0, 0.004, 0.012, 0.017):
            with self.subTest(delay_s=delay_s):
                low, high = 10.0, 40.0
                for _ in range(45):
                    mid = (low + high) / 2
                    if abs(loop_response(mid, delay_s)) > 1.0:
                        low = mid
                    else:
                        high = mid
                self.assertAlmostEqual((low + high) / 2, 20.0, places=10)
                self.assertAlmostEqual(crossover_hz(), 20.0, places=12)

    def test_delay_rotates_without_amplitude_change(self):
        for f in (1.0, 10.0, 20.0, 40.0):
            with self.subTest(f=f):
                ratio = loop_response(f, 0.012) / loop_response(f, 0.0)
                self.assertAlmostEqual(abs(ratio), 1.0, places=12)
                expected_angle = -2 * math.pi * f * (12 / 1000)
                self.assertAlmostEqual(ratio.real, math.cos(expected_angle), places=12)
                self.assertAlmostEqual(ratio.imag, math.sin(expected_angle), places=12)

    def test_manual_margin_examples_and_unwrapped_phase(self):
        for delay_ms, expected in ((0, 120.0), (4, 91.2), (9, 55.2), (12, 33.6), (17, -2.4)):
            with self.subTest(delay_ms=delay_ms):
                self.assertAlmostEqual(phase_margin_deg(delay_ms / 1000), expected)
        self.assertAlmostEqual(loop_phase_deg(20.0, 0.017), -182.4)
        wrapped = math.degrees(cmath.phase(loop_response(20.0, 0.017)))
        self.assertAlmostEqual(wrapped, 177.6)

    def test_phase_goal_and_exact_crossing_boundary(self):
        self.assertAlmostEqual(delay_budget_s(45.0), 75 / 7200, places=12)
        self.assertAlmostEqual(phase_margin_deg(delay_budget_s(45.0)), 45.0)
        self.assertEqual(delay_budget_s(120.0), 0.0)
        self.assertLess(delay_budget_s(121.0), 0.0)
        self.assertAlmostEqual(delay_budget_s(0.0), 1 / 60, places=12)
        boundary = loop_response(20.0, delay_budget_s(0.0))
        self.assertAlmostEqual(boundary.real, -1.0, places=12)
        self.assertAlmostEqual(boundary.imag, 0.0, places=12)

    def test_independent_nyquist_winding_either_side(self):
        self.assertEqual(winding_for_example(0.012), 0)
        self.assertEqual(winding_for_example(0.017), -2)


if __name__ == "__main__":
    unittest.main()
