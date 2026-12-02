import math
import unittest

from reference_droop import Reference, demo_cases, ideal_code, train


class ReferenceDroopTests(unittest.TestCase):
    def setUp(self):
        self.reference = Reference(4.096, 10.0, 1e-6)
        self.args = dict(charge_c=100e-12, period_s=2e-6, input_v=3.0, bits=16)

    def test_each_pulse_matches_superposition(self):
        samples = train(self.reference, count=16, **self.args)
        for number, sample in enumerate(samples):
            # Sum each past impulse's individual contribution to avoid using the recurrence.
            expected_peak = math.fsum(100e-6 * math.exp(-0.2 * k) for k in range(number + 1))
            expected_pre = math.fsum(100e-6 * math.exp(-0.2 * k) for k in range(1, number + 1))
            self.assertAlmostEqual(sample.peak_droop_v, expected_peak, places=14)
            self.assertAlmostEqual(sample.pre_droop_v, expected_pre, places=14)
            self.assertAlmostEqual(sample.time_s, number * 2e-6, places=14)

    def test_steady_average_does_not_depend_on_reservoir_in_this_model(self):
        period = 2e-6
        for capacitance in (1e-6, 4.7e-6):
            reference = Reference(4.096, 10.0, capacitance)
            steady = reference.steady_peak(100e-12, period)
            # Integrate the periodic waveform numerically at midpoints, not via Q/T.
            slices = 400
            mean = math.fsum(steady * math.exp(-(n + 0.5) * period / slices / (10 * capacitance))
                             for n in range(slices)) / slices
            self.assertAlmostEqual(mean, 500e-6, places=10)
            last = train(reference, count=1000, **self.args)[-1]
            self.assertAlmostEqual(last.peak_droop_v, steady, places=14)

    def test_burst_codes_and_budget(self):
        cases = {name: data for name, _, _, data in demo_cases()}
        self.assertEqual([data[-1].code for data in cases.values()], [48006, 48002, 48000, 48001])
        half_lsb = 31.25e-6
        for name, data in cases.items():
            self.assertEqual(data[-1].peak_droop_v <= half_lsb, name == "low-Z recharge")

    def test_recovery_after_burst(self):
        last = train(self.reference, count=16, **self.args)[-1]
        self.assertAlmostEqual(self.reference.recover(last.peak_droop_v, 10e-6)
                               / last.peak_droop_v, 1 / math.e)
        self.assertLess(self.reference.recover(last.peak_droop_v, 50e-6), 4e-6)

    def test_empty_zero_charge_and_saturation(self):
        self.assertEqual(train(self.reference, count=0, **self.args), [])
        for sample in train(self.reference, count=4, **(self.args | {"charge_c": 0})):
            self.assertEqual((sample.pre_droop_v, sample.peak_droop_v, sample.code), (0, 0, 48000))
        self.assertEqual(ideal_code(0, 4.096, 16), 0)
        self.assertEqual(ideal_code(4.097, 4.096, 16), 65535)

    def test_invalid_parameters_and_depleted_reference(self):
        with self.assertRaises(ValueError):
            Reference(4.096, 10, 0)
        for updates in ({"period_s": 0}, {"charge_c": -1e-12}, {"charge_c": 10e-6}):
            with self.subTest(updates=updates), self.assertRaises(ValueError):
                train(self.reference, count=1, **(self.args | updates))


if __name__ == "__main__":
    unittest.main()
