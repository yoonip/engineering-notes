import math
import random
import unittest

from cic_decimator import (
    INPUT_RATE_HZ,
    RATE,
    STAGES,
    CicDecimator,
    compensation_strength,
    normalized_gain,
    three_tap_compensation,
    tone_experiment,
)


def fir_reference(samples, rate, stages, delay):
    # Form the exact FIR by convolving finite boxes, then sample on the selected phase.
    taps = [1]
    width = rate * delay
    for _ in range(stages):
        next_taps = [0] * (len(taps) + width - 1)
        for index, tap in enumerate(taps):
            for offset in range(width):
                next_taps[index + offset] += tap
        taps = next_taps
    return [
        sum(tap * samples[n - k] for k, tap in enumerate(taps[:n + 1]))
        for n in range(rate - 1, len(samples), rate)
    ]


class CicDecimatorTest(unittest.TestCase):
    def test_hand_calculated_impulses(self):
        self.assertEqual(CicDecimator(4, 2).process([1] + [0] * 11), [4, 0, 0])
        self.assertEqual(CicDecimator(4, 2).process([0] * 3 + [1] + [0] * 8), [1, 3, 0])

    def test_signed_constant_reaches_full_precision_gain(self):
        for rate, stages, delay in ((4, 1, 1), (8, 2, 2), (64, 3, 1)):
            for sample in (7, -3):
                result = CicDecimator(rate, stages, delay).process([sample] * (rate * 20))
                self.assertEqual(result[-1], sample * (rate * delay) ** stages)

    def test_fir_reference_and_chunk_invariance(self):
        rng = random.Random(319)
        samples = [rng.randrange(-1024, 1024) for _ in range(501)]
        for rate, stages, delay in ((2, 1, 1), (4, 2, 2), (8, 3, 2), (64, 3, 1)):
            expected = fir_reference(samples, rate, stages, delay)
            self.assertEqual(CicDecimator(rate, stages, delay).process(samples), expected)
            stream = CicDecimator(rate, stages, delay)
            observed = []
            for offset in range(0, len(samples), 37):
                observed.extend(stream.process(samples[offset:offset + 37]))
            self.assertEqual(observed, expected)

    def test_reset_at_block_boundaries_loses_output_phases(self):
        samples = [7] * 96
        stream = CicDecimator(8, 2)
        joined = stream.process(samples[:13]) + stream.process(samples[13:])
        split = CicDecimator(8, 2).process(samples[:13])
        split += CicDecimator(8, 2).process(samples[13:])
        self.assertEqual(len(joined), 12)
        self.assertEqual(len(split), 11)
        self.assertNotEqual(joined[:3], split[:3])

    def test_frequency_response_and_alias(self):
        self.assertEqual(normalized_gain(0, INPUT_RATE_HZ, RATE, STAGES), 1)
        self.assertLess(normalized_gain(48_000, INPUT_RATE_HZ, RATE, STAGES), 1e-12)
        self.assertLess(normalized_gain(96_000, INPUT_RATE_HZ, RATE, STAGES), 1e-12)
        for tone in (5_000, 43_000):
            expected = normalized_gain(tone, INPUT_RATE_HZ, RATE, STAGES)
            self.assertAlmostEqual(tone_experiment(tone, 5_000), expected, delta=3e-5)

    def test_small_compensator_at_dc_and_target(self):
        strength = compensation_strength()
        self.assertAlmostEqual(three_tap_compensation([1, 1, 1, 1], strength)[-1], 1)
        self.assertAlmostEqual(tone_experiment(10_000, 10_000, compensate=True), 1, delta=3e-5)
        self.assertLess(20 * math.log10(tone_experiment(20_000, 20_000, compensate=True)), -3)

    def test_invalid_parameters(self):
        for params in ((1, 1, 1), (2, 0, 1), (2, 1, 0)):
            with self.assertRaises(ValueError):
                CicDecimator(*params)
        with self.assertRaises(ValueError):
            normalized_gain(-1, INPUT_RATE_HZ, RATE, STAGES)
        with self.assertRaises(ValueError):
            compensation_strength(0)


if __name__ == "__main__":
    unittest.main()
