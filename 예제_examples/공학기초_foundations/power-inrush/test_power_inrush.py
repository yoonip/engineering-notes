import unittest
from math import inf, nan

from power_inrush import Startup, minimum_ramp_s


def midpoint_integral(model, seconds, index, steps=20_000):
    dt = seconds / steps
    return sum(model(dt * (i + 0.5))[index] for i in range(steps)) * dt


class PowerInrushTest(unittest.TestCase):
    def test_rc_peaks_and_hand_checked_time_constants(self):
        setup = Startup()
        self.assertEqual(setup.resistive(0.0), (0.0, 2.5, 12.5))
        self.assertAlmostEqual(setup.resistive(0.940e-3)[0], 3.160602794, places=8)
        self.assertAlmostEqual(setup.resistive(0.940e-3)[1], 0.919698603, places=8)
        self.assertAlmostEqual(setup.resistive_time_s(0.9) - setup.resistive_time_s(0.1),
                               0.0020653911, places=10)

    def test_linear_ramp_and_endpoint(self):
        setup = Startup()
        self.assertAlmostEqual(setup.linear_ramp(0.0)[2], 1.175)
        voltage, current, power = setup.linear_ramp(0.005)
        self.assertEqual(voltage, 2.5)
        self.assertAlmostEqual(current, 0.235)
        self.assertAlmostEqual(power, 0.5875)
        self.assertEqual(setup.linear_ramp(0.010), (5.0, 0.0, 0.0))

    def test_charge_and_loss_by_independent_numeric_integrals(self):
        for setup, charge, loss in (
            (Startup(), 0.00235, 0.005875),
            (Startup(initial_v=2.0), 0.00141, 0.002115),
        ):
            for model, stop in ((setup.resistive, 20 * setup.tau_s),
                                (setup.linear_ramp, setup.ramp_s)):
                with self.subTest(initial_v=setup.initial_v, model=model.__name__):
                    self.assertAlmostEqual(midpoint_integral(model, stop, 1), charge,
                                           delta=1e-9)
                    self.assertAlmostEqual(midpoint_integral(model, stop, 2), loss,
                                           delta=1e-9)

    def test_source_budget_corner_and_precharged_input(self):
        nominal = Startup()
        corner = Startup(capacitor_f=564e-6, ramp_s=8e-3)
        self.assertAlmostEqual(minimum_ramp_s(nominal, 0.35, 0.10), 9.4e-3)
        self.assertAlmostEqual(minimum_ramp_s(corner, 0.35, 0.10), 11.28e-3)
        self.assertLess(nominal.ramp_peak_a + 0.10, 0.35)
        self.assertAlmostEqual(corner.ramp_peak_a + 0.10, 0.4525)
        self.assertGreater(corner.ramp_peak_a + 0.10, 0.35)
        self.assertAlmostEqual(Startup(initial_v=2.0).ramp_peak_a, 0.141)
        self.assertEqual(Startup(initial_v=5.0).linear_ramp(0), (5.0, 0.0, 0.0))

    def test_invalid_range_rejected(self):
        for values in ({"resistance_ohm": 0}, {"capacitor_f": -1}, {"ramp_s": inf},
                       {"initial_v": 7}, {"supply_v": nan}):
            with self.assertRaises(ValueError):
                Startup(**values)
        setup = Startup()
        for method, value in ((setup.linear_ramp, -1), (setup.resistive, nan),
                              (setup.resistive_time_s, 1)):
            with self.assertRaises(ValueError):
                method(value)
        with self.assertRaises(ValueError):
            minimum_ramp_s(setup, 0.35, 0.35)


if __name__ == "__main__":
    unittest.main()
