import math
import unittest

from derivative_filter import DERIVATIVE_GAIN, FILTER_TIME, SAMPLE_PERIOD, Derivative, examples, run


class DerivativeTest(unittest.TestCase):
    def test_reference_step_and_geometric_tail(self):
        step, _, _ = examples()
        raw = run(step, tau=0.0, weight=1.0)
        filtered = run(step, tau=FILTER_TIME, weight=1.0)
        measured = run(step, tau=FILTER_TIME, weight=0.0)
        self.assertEqual(raw[5:7], [2.0, 0.0])
        self.assertEqual(measured, [0.0] * len(step.reference))
        for age in range(20):
            self.assertAlmostEqual(filtered[5 + age], 0.4 * 0.8 ** age, places=14)

    def test_ramp_sign_and_settling(self):
        _, ramp, _ = examples()
        filtered = run(ramp, tau=FILTER_TIME, weight=0.0)
        fixed = run(ramp, tau=0.0, weight=0.0)
        for n in range(1, 36):
            self.assertAlmostEqual(fixed[4 + n], -0.01, places=14)
            self.assertAlmostEqual(filtered[4 + n], -0.01 * (1.0 - 0.8 ** n), places=14)

    def test_alternating_noise_steady_amplitude(self):
        _, _, noise = examples()
        raw = run(noise, tau=0.0, weight=0.0)
        filtered = run(noise, tau=FILTER_TIME, weight=0.0)
        # Steady output flips each tick; initialization adds a decaying offset.
        for i in range(1, len(noise.measurement)):
            expected_raw = -(-1) ** i * 0.08
            steady = expected_raw / 9.0
            transient = (0.08 / 9.0) * 0.8 ** i
            self.assertAlmostEqual(raw[i], expected_raw, places=13)
            self.assertAlmostEqual(filtered[i], steady + transient, places=14)

    def test_dc_bias_and_separate_reference_weight(self):
        zero = Derivative(SAMPLE_PERIOD, FILTER_TIME, DERIVATIVE_GAIN, weight=0.0)
        partial = Derivative(SAMPLE_PERIOD, FILTER_TIME, DERIVATIVE_GAIN, weight=0.25)
        self.assertEqual(zero.update(7.0, 10.0), 0.0)
        self.assertEqual(partial.update(7.0, 10.0), 0.0)
        self.assertEqual(zero.update(8.0, 10.0), 0.0)
        self.assertAlmostEqual(partial.update(8.0, 10.0), 0.1)
        self.assertAlmostEqual(zero.update(8.0, 11.0), -0.4)

    def test_invalid_values_do_not_advance_state(self):
        for dt, tau, gain, weight in (
            (0, 0.04, 0.02, 0), (0.01, -0.04, 0.02, 0),
            (0.01, 0.04, -0.02, 0), (0.01, 0.04, 0.02, 1.5),
            (math.inf, 0.04, 0.02, 0),
        ):
            with self.subTest(dt=dt, tau=tau, gain=gain, weight=weight):
                with self.assertRaises(ValueError):
                    Derivative(dt, tau, gain, weight)
        filt = Derivative(0.01, 0.04, 0.02, 0.0)
        filt.update(0.0, 5.0)
        with self.assertRaises(ValueError):
            filt.update(0.0, math.nan)
        self.assertAlmostEqual(filt.update(0.0, 6.0), -0.4)


if __name__ == "__main__":
    unittest.main()
