"""Cross-check the closed form against dc limits, charge and integrated KCL."""

import math
import unittest

from capacitive_crosstalk import CoupledInput


def integrate_charge(circuit, swing_v, rise_s, sample_s):
    """Advance input-node charge with RK4, stepping at the ramp boundary."""
    capacitance = circuit.input_f + circuit.mutual_f
    charge = 0.0
    slope = swing_v / rise_s
    for span, ramp_slope in (
        (min(sample_s, rise_s), slope),
        (max(sample_s - rise_s, 0.0), 0.0),
    ):
        count = max(1, math.ceil(500 * span / (circuit.bias_ohm * capacitance)))
        dt = span / count
        injected_current = circuit.mutual_f * ramp_slope

        def net_current(q):
            return injected_current - (q / capacitance) / circuit.bias_ohm

        for _ in range(count):
            k1 = net_current(charge)
            k2 = net_current(charge + dt * k1 / 2)
            k3 = net_current(charge + dt * k2 / 2)
            k4 = net_current(charge + dt * k3)
            charge += dt * (k1 + 2 * k2 + 2 * k3 + k4) / 6

    return charge / capacitance


class CoupledInputTests(unittest.TestCase):
    def setUp(self):
        self.model = CoupledInput(0.5e-12, 4.5e-12, 2000)

    def test_step_jumps_by_charge_sharing_and_then_decays(self):
        self.assertEqual(self.model.voltage(-1e-9, 3.3, 0), 0.0)
        self.assertAlmostEqual(self.model.voltage(0, 3.3, 0), 0.330, places=12)
        self.assertAlmostEqual(self.model.voltage(1e-8, 3.3, 0), 0.330 / math.e, places=12)
        self.assertLess(self.model.voltage(100e-9, 3.3, 0), 0.00002)

    def test_ramp_matches_independent_charge_integration(self):
        models = (self.model, CoupledInput(0.5e-12, 9.5e-12, 500))
        for circuit in models:
            for rise_s in (1e-9, 10e-9, 40e-9):
                for swing_v in (3.3, -1.8):
                    for time_s in (0.0, rise_s / 2, rise_s, rise_s + 17e-9):
                        with self.subTest(circuit=circuit, rise=rise_s, swing=swing_v, time=time_s):
                            expected = integrate_charge(circuit, swing_v, rise_s, time_s)
                            self.assertAlmostEqual(circuit.voltage(time_s, swing_v, rise_s),
                                                   expected, places=11)

    def test_peak_is_at_end_of_ramp_and_moves_with_slew(self):
        for rise_s in (1e-9, 10e-9, 40e-9):
            samples = [self.model.voltage(rise_s * k / 20, 3.3, rise_s) for k in range(41)]
            self.assertEqual(samples.index(max(samples)), 20)
        self.assertAlmostEqual(self.model.voltage(10e-9, 3.3, 10e-9), 0.208599784413424,
                               places=12)
        peaks = [self.model.voltage(edge, 3.3, edge) for edge in (0, 1e-9, 10e-9, 40e-9)]
        self.assertTrue(all(a > b for a, b in zip(peaks, peaks[1:])))

    def test_bias_and_probe_capacitance_change_the_peak(self):
        stronger_pull = CoupledInput(0.5e-12, 4.5e-12, 500)
        loaded = CoupledInput(0.5e-12, 9.5e-12, 2000)
        self.assertAlmostEqual(stronger_pull.voltage(10e-9, 3.3, 10e-9),
                               self.model.voltage(40e-9, 3.3, 40e-9), places=12)
        self.assertAlmostEqual(loaded.voltage(0, 3.3, 0), 0.165, places=12)
        self.assertAlmostEqual(loaded.tau_s, 20e-9, places=16)

    def test_no_coupling_and_no_input_change(self):
        uncoupled = CoupledInput(0, 4.5e-12, 2000)
        self.assertEqual(uncoupled.voltage(1e-9, 3.3, 10e-9), 0.0)
        self.assertEqual(self.model.voltage(1e-9, 0.0, 10e-9), 0.0)

    def test_rejects_invalid_parameters(self):
        for params in ((-1e-12, 4.5e-12, 2000), (0, 0, 2000), (0, 4.5e-12, math.inf)):
            with self.subTest(params=params), self.assertRaises(ValueError):
                CoupledInput(*params)
        with self.assertRaises(ValueError):
            self.model.voltage(0.0, 3.3, -1e-9)


if __name__ == "__main__":
    unittest.main()
