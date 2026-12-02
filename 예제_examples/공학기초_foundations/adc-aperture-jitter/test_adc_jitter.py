import math
import unittest

from adc_jitter import (
    combine_snr_db, evaluate_tone, examples, flat_ssb_to_jitter, jitter_snr_db,
    standard_noise,
)


class ApertureJitterTests(unittest.TestCase):
    def test_reference_values_and_frequency_scaling(self):
        self.assertAlmostEqual(jitter_snr_db(1e6, 200e-15), 118.0158027196, places=8)
        self.assertAlmostEqual(jitter_snr_db(80e6, 200e-15), 79.9540029798, places=8)
        difference = jitter_snr_db(20e6, 200e-15) - jitter_snr_db(40e6, 200e-15)
        self.assertAlmostEqual(difference, 6.0205999133, places=8)

    def test_coherent_points_match_small_signal_model(self):
        low, high = examples()
        for row in (low, high):
            self.assertAlmostEqual(row.timing_rms_s * 1e15, 200.0, places=8)
            self.assertAlmostEqual(row.signal_rms, math.sqrt(0.5))
            self.assertLess(abs(row.exact_snr_db - jitter_snr_db(row.input_hz, 200e-15)), 0.07)
            self.assertAlmostEqual(row.exact_error_rms / row.linear_error_rms, 1, places=5)
        self.assertGreater(high.exact_error_rms / low.exact_error_rms, 79)

    def test_large_shift_against_independent_trigonometric_oracle(self):
        count, tone = 64, 3
        shift = math.pi / 2
        delay = shift / (math.tau * tone)
        result = evaluate_tone(count, tone, [delay] * 32 + [-delay] * 32)
        self.assertAlmostEqual(result.exact_error_rms, 1.0)
        self.assertAlmostEqual(result.linear_error_rms, shift / math.sqrt(2))
        self.assertGreater(result.exact_snr_db - jitter_snr_db(tone, delay), 0.8)

    def test_flat_phase_noise_and_noise_budget(self):
        # Reference rounded from 45-digit Decimal arithmetic with an independent pi literal.
        self.assertAlmostEqual(flat_ssb_to_jitter(100e6, -150, 1e3, 1e6) * 1e15, 71.1406573131, places=8)
        self.assertAlmostEqual(flat_ssb_to_jitter(100e6, -150, 1e3, 1e7) * 1e15, 225.0678248040, places=8)
        self.assertAlmostEqual(combine_snr_db(80, 80), 76.9897000434, places=8)
        self.assertEqual(combine_snr_db(math.inf, 80), 80.0)

    def test_zero_jitter_and_invalid_inputs(self):
        result = evaluate_tone(256, 7, (0.0,) * 128)
        self.assertEqual(result.exact_error_rms, 0)
        self.assertEqual(result.exact_snr_db, math.inf)
        self.assertEqual(jitter_snr_db(40e6, 0), math.inf)
        with self.assertRaises(ValueError):
            evaluate_tone(256, 64, (1e-9,) * 128)
        with self.assertRaises(ValueError):
            evaluate_tone(256, 3, (math.nan,) * 128)
        with self.assertRaises(ValueError):
            flat_ssb_to_jitter(100e6, -150, 1e6, 1e3)
        with self.assertRaises(ValueError):
            jitter_snr_db(1e6, -1e-12)
        with self.assertRaises(ValueError):
            standard_noise(1)


if __name__ == "__main__":
    unittest.main()
