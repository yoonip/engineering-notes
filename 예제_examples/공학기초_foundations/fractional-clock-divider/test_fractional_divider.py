import unittest
from fractions import Fraction
from itertools import accumulate
from math import floor, gcd

from fractional_divider import (
    FractionalDivider,
    baud_for_divisor,
    bit_edges,
    nearest_divisor_fields,
    uart_example,
)


class FractionalDividerTests(unittest.TestCase):
    def test_hand_calculated_eight_periods(self):
        model = FractionalDivider(2, 3, 8)
        self.assertEqual(model.periods(8), [2, 2, 3, 2, 2, 3, 2, 3])
        self.assertEqual(model.remainder, 0)
        self.assertEqual(model.periods(4), [2, 2, 3, 2])

    def test_edges_match_independent_rational_calculation(self):
        for scale in range(1, 33):
            for fraction in range(scale):
                with self.subTest(scale=scale, fraction=fraction):
                    divisor = Fraction(7 * scale + fraction, scale)
                    model = FractionalDivider(7, fraction, scale)
                    cycle = scale // gcd(fraction, scale)
                    periods = model.periods(2 * cycle)
                    edges = list(accumulate(periods))
                    self.assertTrue(all(period in {7, 8} for period in periods))
                    self.assertEqual(edges, [floor(k * divisor) for k in range(1, len(edges) + 1)])
                    self.assertTrue(all(-1 < edge - k * divisor <= 0
                                        for k, edge in enumerate(edges, start=1)))
                    self.assertEqual(sum(periods[:cycle]), cycle * divisor)
                    self.assertEqual(periods[:cycle], periods[cycle:])

    def test_chunk_boundaries_preserve_accumulator(self):
        model = FractionalDivider(2, 3, 8)
        self.assertEqual(model.periods(0), [])
        self.assertEqual(model.periods(2), [2, 2])
        self.assertEqual(model.periods(1), [3])
        self.assertEqual(model.periods(5), [2, 2, 3, 2, 3])
        self.assertEqual(model.remainder, 0)

    def test_quantization_ties_and_integer_carry(self):
        self.assertEqual(nearest_divisor_fields(Fraction(65, 64), 32), (1, 1))
        self.assertEqual(nearest_divisor_fields(Fraction(127, 64), 32), (2, 0))
        self.assertEqual(nearest_divisor_fields(Fraction(3), 32), (3, 0))

    def test_uart_fields_rates_and_edges(self):
        requested, integer, fractional = uart_example()
        self.assertEqual(requested, Fraction(625, 24))
        self.assertEqual(integer, (26, 0))
        self.assertEqual(fractional, (26, 3))
        self.assertEqual(baud_for_divisor(48_000_000, 16, Fraction(26)), Fraction(1_500_000, 13))
        self.assertEqual(baud_for_divisor(48_000_000, 16, Fraction(1667, 64)), Fraction(192_000_000, 1667))
        self.assertEqual(bit_edges(FractionalDivider(*integer, 1), 16, 10)[-1], 4160)
        self.assertEqual(bit_edges(FractionalDivider(*fractional, 64), 16, 10),
                         [0, 416, 833, 1250, 1667, 2083, 2500, 2917, 3334, 3750, 4167])

    def test_invalid_settings_raise(self):
        for arguments in ((0, 0, 1), (1, 0, 0), (1, 2, 2), (1, -1, 2)):
            with self.assertRaises(ValueError):
                FractionalDivider(*arguments)
        with self.assertRaises(ValueError):
            FractionalDivider(1, 0, 1).periods(-1)
        with self.assertRaises(ValueError):
            nearest_divisor_fields(Fraction(3, 4), 64)
        with self.assertRaises(ValueError):
            bit_edges(FractionalDivider(1, 0, 1), 0, 1)


if __name__ == "__main__":
    unittest.main()
