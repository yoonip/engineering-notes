import unittest

from thermocouple_cjc import MAX_C, MIN_C, compensate_c, reference_c, reference_mv


# Discrete values transcribed from Monograph 175 Table B7.1.1 (rounded to 0.001 mV).
NIST_TABLE_MV = {
    -200: -5.891,
    -100: -3.554,
    -20: -0.778,
    0: 0.000,
    25: 1.000,
    50: 2.023,
    100: 4.096,
    200: 8.138,
    400: 16.397,
    1000: 41.276,
    1372: 54.886,
}


class TypeKTest(unittest.TestCase):
    def test_polynomial_against_published_voltage_table(self):
        for temperature, millivolts in NIST_TABLE_MV.items():
            with self.subTest(temperature=temperature):
                self.assertAlmostEqual(reference_mv(temperature), millivolts, places=3)

    def test_terminal_changes_using_published_table_as_raw_input(self):
        for hot, terminal in ((100, 0), (100, 25), (100, 50), (200, 50),
                              (-20, 25), (0, -20), (25, 25)):
            with self.subTest(hot=hot, terminal=terminal):
                raw_mv = round(NIST_TABLE_MV[hot] - NIST_TABLE_MV[terminal], 3)
                self.assertAlmostEqual(compensate_c(raw_mv, terminal), hot, delta=0.04)

    def test_fixed_terminal_and_temperature_addition_miss_the_target(self):
        raw_mv_at_50 = 2.073  # 4.096 - 2.023 from the independent NIST table.
        self.assertAlmostEqual(compensate_c(raw_mv_at_50, 50), 100, delta=0.04)
        self.assertAlmostEqual(compensate_c(raw_mv_at_50, 25), 75.35, delta=0.04)
        self.assertAlmostEqual(reference_c(raw_mv_at_50) + 50, 101.21, delta=0.04)

    def test_round_trip_endpoints_and_increasing_integer_grid(self):
        temperatures = range(int(MIN_C), int(MAX_C) + 1)
        voltages = [reference_mv(temperature) for temperature in temperatures]
        self.assertTrue(all(a < b for a, b in zip(voltages, voltages[1:])))
        for expected, voltage in zip(temperatures, voltages):
            self.assertAlmostEqual(reference_c(voltage), expected, delta=1e-7)
        for hot in (MIN_C, MAX_C):
            self.assertEqual(compensate_c(reference_mv(hot) - reference_mv(50), 50), hot)

    def test_reject_invalid_values(self):
        for temperature in (-201, 1373, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                compensate_c(0, temperature)
        for millivolts in (-6, 60, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                compensate_c(millivolts, 0)


if __name__ == "__main__":
    unittest.main()
