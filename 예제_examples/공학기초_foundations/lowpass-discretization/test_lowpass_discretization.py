import cmath
import math
import unittest

from lowpass_discretization import LowPassState, designs


class DiscretizationTests(unittest.TestCase):
    def setUp(self):
        self.sample_hz, self.cutoff_hz = 1000.0, 300.0
        self.filters = designs(self.sample_hz, self.cutoff_hz)

    def test_held_input_matches_closed_form_on_each_constant_segment(self):
        state = LowPassState(self.filters["ZOH"])
        samples = [state.update(level) for level in [2.0] * 3 + [-0.5] * 4 + [0.0]]
        time_constant = 1 / (2 * math.pi * self.cutoff_hz)
        def continuously_held(elapsed_samples):
            return math.exp(-elapsed_samples / (self.sample_hz * time_constant))

        first_segment = [
            2 * (1 - continuously_held(n)) for n in range(4)
        ]
        second_segment = [
            -0.5 + (first_segment[-1] + 0.5) * continuously_held(n)
            for n in range(1, 5)
        ]
        for actual, expected in zip(samples, first_segment + second_segment):
            self.assertAlmostEqual(actual, expected, places=13)

    def test_prewarp_matches_complex_analog_gain_at_requested_corner(self):
        expected = 1 / (1 + 1j)
        actual = self.filters["Prewarped Tustin"].response(self.cutoff_hz)
        self.assertAlmostEqual(abs(actual - expected), 0.0, places=14)
        self.assertLess(abs(self.filters["Tustin"].response(self.cutoff_hz)), abs(expected))

    def test_tustin_corner_can_be_found_without_the_arctangent_formula(self):
        design = self.filters["Tustin"]
        lower, upper = 0.0, self.sample_hz / 2
        for _ in range(40):
            middle = (lower + upper) / 2
            if abs(design.response(middle)) ** 2 > 0.5:
                lower = middle
            else:
                upper = middle
        crossing = (lower + upper) / 2
        expected = self.sample_hz / math.pi * math.atan(math.pi * self.cutoff_hz / self.sample_hz)
        self.assertAlmostEqual(crossing, expected, places=8)

    def test_nyquist_dc_and_step_boundaries(self):
        for name, design in self.filters.items():
            with self.subTest(name=name):
                self.assertAlmostEqual(abs(design.response(0)), 1.0)
                if name != "ZOH":
                    self.assertEqual(abs(design.response(self.sample_hz / 2)), 0.0)
        decay = math.exp(-2 * math.pi * self.cutoff_hz / self.sample_hz)
        self.assertAlmostEqual(abs(self.filters["ZOH"].response(500)), (1 - decay) / (1 + decay))
        self.assertGreater(abs(self.filters["ZOH"].response(500)) ** 2, 0.5)
        zoh = LowPassState(self.filters["ZOH"])
        prewarped = LowPassState(self.filters["Prewarped Tustin"])
        self.assertEqual(zoh.update(1.0), 0.0)
        self.assertGreater(zoh.update(1.0), 0.0)
        self.assertLess(prewarped.update(1.0), 1.0)
        self.assertGreater(prewarped.update(1.0), 1.0)
        self.assertLess(prewarped.update(1.0), 1.0)

    def test_sample_recurrence_against_coherent_sine_projection(self):
        for frequency in (50, 300, 450):
            omega = 2 * math.pi * frequency / self.sample_hz
            rotation = [cmath.exp(1j * omega * n) for n in range(1200)]
            for name, design in self.filters.items():
                with self.subTest(name=name, frequency=frequency):
                    state = LowPassState(design)
                    outputs = [state.update(phase.real) for phase in rotation]
                    steady_outputs = outputs[200:]
                    steady_phases = rotation[200:]
                    projected = 2 / len(steady_outputs) * sum(
                        output * phase.conjugate()
                        for output, phase in zip(steady_outputs, steady_phases)
                    )
                    self.assertAlmostEqual(abs(projected - design.response(frequency)), 0.0, places=12)

    def test_invalid_frequencies(self):
        with self.assertRaises(ValueError):
            designs(1000.0, 500.0)
        with self.assertRaises(ValueError):
            designs(math.inf, 300.0)
        with self.assertRaises(ValueError):
            designs(1000.0, 1e-100)
        with self.assertRaises(ValueError):
            self.filters["ZOH"].response(-1.0)
        with self.assertRaises(ValueError):
            self.filters["Tustin"].response(501.0)


if __name__ == "__main__":
    unittest.main()
