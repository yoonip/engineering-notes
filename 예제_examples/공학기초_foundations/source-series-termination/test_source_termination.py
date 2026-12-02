import unittest

from source_termination import CASES, Line, Step, probe_steps


class SourceTerminationTests(unittest.TestCase):
    def test_nominal_times_and_levels_at_all_three_probes(self):
        line = CASES["matched source"]
        self.assertEqual(probe_steps(line, 0.0, 8), [Step(0.0, 1.65), Step(2.0, 3.3)])
        self.assertEqual(probe_steps(line, 0.5, 8), [Step(0.5, 1.65), Step(1.5, 3.3)])
        self.assertEqual(probe_steps(line, 1.0, 8), [Step(1.0, 3.3)])

    def test_midline_plateau_length_falls_to_zero_at_far_end(self):
        line = CASES["matched source"]
        for quarter, expected in ((0, 2.0), (1, 1.5), (2, 1.0), (3, 0.5)):
            with self.subTest(quarter=quarter):
                first, full = probe_steps(line, quarter / 4, 8)
                self.assertEqual(full.time_ns - first.time_ns, expected)
        self.assertEqual(len(probe_steps(line, 1.0, 8)), 1)

    def test_unterminated_low_source_r_first_three_load_levels(self):
        steps = probe_steps(CASES["no series resistor"], 1.0, 5.0)
        self.assertEqual([s.time_ns for s in steps], [1.0, 3.0, 5.0])
        for step, hand_value in zip(steps, (33 / 7, 132 / 49, 1221 / 343)):
            self.assertAlmostEqual(step.voltage, hand_value, places=12)

    def test_excess_source_resistance_delays_high_threshold(self):
        first, second = probe_steps(CASES["extra source resistance"], 1.0, 3.0)
        self.assertAlmostEqual(first.voltage, 33 / 17, places=12)
        self.assertAlmostEqual(second.voltage, 792 / 289, places=12)
        self.assertLess(first.voltage, 2.31)
        self.assertGreater(second.voltage, 2.31)

    def test_matched_load_and_dc_voltage_divider(self):
        steps = probe_steps(CASES["50-ohm load to ground"], 1.0, 8.0)
        self.assertEqual([s.time_ns for s in steps], [1.0])
        self.assertAlmostEqual(steps[0].voltage, 2.357142857142857)
        # Kirchhoff's DC divider when the finite-load reflections have settled.
        line = Line(3.3, 50, 15, 75, 1)
        for pos in (0.0, 0.5, 1.0):
            self.assertAlmostEqual(probe_steps(line, pos, 60)[-1].voltage, 2.75, places=12)

    def test_short_cancels_voltage_and_ideal_open_still_reflects(self):
        short = Line(1, 50, 20, 0, 1)
        self.assertEqual(probe_steps(short, 1.0, 7.0), [])
        ideal_open = Line(1, 50, 0, None, 1)
        self.assertEqual(probe_steps(ideal_open, 1.0, 5.0),
                         [Step(1.0, 2.0), Step(3.0, 0.0), Step(5.0, 2.0)])

    def test_horizon_and_invalid_parameters(self):
        line = CASES["matched source"]
        self.assertEqual(probe_steps(line, 1.0, 0.99), [])
        self.assertEqual(probe_steps(line, 1.0, 1.0), [Step(1.0, 3.3)])
        self.assertEqual(probe_steps(line, 0.0, 0.0), [Step(0.0, 1.65)])
        for position, horizon in ((1.01, 1), (-0.1, 1), (0, -1), (0, float("inf"))):
            with self.subTest(position=position, horizon=horizon):
                with self.assertRaises(ValueError):
                    probe_steps(line, position, horizon)
        with self.assertRaises(ValueError):
            Line(1, 0, 20, None, 1)


if __name__ == "__main__":
    unittest.main()
