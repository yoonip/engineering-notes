import math
import unittest
from fractions import Fraction
from itertools import permutations

from sum_order import (
    CHUNKS, LARGE, SMALL, chunk_sums, exact_binary_sum, kahan_sum, left_sum,
    neumaier_sum, pairwise_sum,
)


class SummationOrderTest(unittest.TestCase):
    def test_associativity_and_lost_low_bit(self):
        self.assertEqual(math.nextafter(LARGE, math.inf) - LARGE, 4.0)
        self.assertEqual((LARGE + -LARGE) + 1.0, 1.0)
        self.assertEqual(LARGE + (-LARGE + 1.0), 0.0)
        self.assertEqual(exact_binary_sum(SMALL), Fraction(1))

    def test_six_orders_against_hand_calculated_result(self):
        orders = list(permutations(SMALL))
        self.assertEqual({left_sum(order) for order in orders}, {0.0, 1.0})
        self.assertEqual({kahan_sum(order) for order in orders}, {0.0, 1.0})
        for order in orders:
            self.assertEqual(exact_binary_sum(order), Fraction(1))
            self.assertEqual(neumaier_sum(order), 1.0)
            self.assertEqual(math.fsum(order), 1.0)

    def test_tree_and_left_sum_can_lose_different_terms(self):
        values = (LARGE, 1.0, -LARGE, 1.0)
        self.assertEqual(exact_binary_sum(values), Fraction(2))
        self.assertEqual(left_sum(values), 1.0)
        self.assertEqual(pairwise_sum(values), 0.0)
        self.assertEqual(neumaier_sum(values), 2.0)

    def test_empty_odd_and_exact_binary_fractions(self):
        for method in (left_sum, pairwise_sum, kahan_sum, neumaier_sum, math.fsum):
            self.assertEqual(method(()), 0.0)
            self.assertEqual(method((0.5, 0.125, -1.0)), -0.375)
            self.assertEqual(method((0.25, 1.5, -2.0, 0.125) * 1024), -128.0)

    def test_exact_input_float_differs_from_exact_decimal(self):
        reference = Fraction(3602879701896397, 36028797018963968)
        self.assertEqual(exact_binary_sum((0.1,)), reference)
        values = (0.1,) * 10_000
        expected = reference * 10_000
        self.assertEqual(exact_binary_sum(values), expected)
        self.assertNotEqual(expected, Fraction(1000))
        left_error = abs(Fraction.from_float(left_sum(values)) - expected)
        fsum_error = abs(Fraction.from_float(math.fsum(values)) - expected)
        self.assertGreater(left_error, fsum_error)

    def test_merge_only_receives_rounded_partials(self):
        self.assertEqual(exact_binary_sum(CHUNKS), Fraction(7))
        self.assertEqual([chunk_sums(CHUNKS, k)[1] for k in (1, 2, 4, 8)], [6, 5, 6, 6])
        self.assertEqual(chunk_sums(CHUNKS, 2, math.fsum, math.fsum)[1], 5)
        self.assertEqual(math.fsum(CHUNKS), 7)
        self.assertEqual(chunk_sums((1.0, 2.0, 3.0), 2), ([3.0, 3.0], 6.0))
        with self.assertRaises(ValueError):
            chunk_sums(CHUNKS, 0)


if __name__ == "__main__":
    unittest.main()
