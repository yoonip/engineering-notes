import math
import unittest

import two_tone_im3 as im3


class TwoToneIm3Test(unittest.TestCase):
    def assert_bin(self, samples, frequency, expected):
        coefficient = im3.tone(samples, frequency)
        self.assertAlmostEqual(coefficient.real, expected, delta=2e-13)
        self.assertAlmostEqual(coefficient.imag, 0, delta=2e-13)

    def test_dft_scale_and_phase_from_known_coefficients(self):
        samples = [0.5 * math.cos(math.tau * i / 16) + 0.3 * math.sin(math.tau * i / 16)
                   for i in range(16)]
        self.assertAlmostEqual(im3.tone(samples, 1), 0.5 - 0.3j)
        with self.assertRaises(ValueError):
            im3.tone(samples, 8)

    def test_equal_tones_have_the_hand_calculated_bins(self):
        samples = im3.capture(0.10, 0.10)
        for frequency, expected in {
            45: -0.00075,
            51: 0.19775,
            57: 0.19775,
            63: -0.00075,
            153: -0.00025,
            159: -0.00075,
            165: -0.00075,
            171: -0.00025,
        }.items():
            self.assert_bin(samples, frequency, expected)
        for frequency in (6, 44, 46, 64, 108):
            self.assert_bin(samples, frequency, 0)

    def test_asymmetric_tones_make_distinct_products(self):
        samples = im3.capture(0.20, 0.10)
        self.assert_bin(samples, 45, -0.003)
        self.assert_bin(samples, 63, -0.0015)

    def test_disable_cubic_or_remove_second_tone(self):
        linear = im3.capture(0.10, 0.10, cubic=0.0)
        one_tone = im3.capture(0.10, 0.0)
        for frequency in (45, 63):
            self.assert_bin(linear, frequency, 0)
            self.assert_bin(one_tone, frequency, 0)
        self.assert_bin(linear, 51, 0.20)
        self.assert_bin(one_tone, 153, -0.00025)

    def test_fit_slopes_and_check_reference_intercepts(self):
        low_fund, low_im3 = im3.levels(0.01)
        high_fund, high_im3 = im3.levels(0.02)
        change = 20 * math.log10(2)
        self.assertAlmostEqual((high_fund - low_fund) / change, 1.0, delta=0.001)
        self.assertAlmostEqual((high_im3 - low_im3) / change, 3.0, delta=1e-8)
        iip3, oip3 = im3.intercept_estimate(0.02)
        self.assertAlmostEqual(iip3, 4.259687, delta=0.003)
        self.assertAlmostEqual(oip3, 10.280287, delta=0.007)

    def test_compression_shifts_the_two_tone_intercept_estimate(self):
        weak, _ = im3.levels(0.02)
        strong, _ = im3.levels(0.32)
        self.assertGreater(weak - im3.db(0.04), -0.01)
        self.assertLess(strong - im3.db(0.64), -1)
        self.assertLess(im3.intercept_estimate(0.32)[1],
                        im3.intercept_estimate(0.02)[1] - 1.5)


if __name__ == "__main__":
    unittest.main()
