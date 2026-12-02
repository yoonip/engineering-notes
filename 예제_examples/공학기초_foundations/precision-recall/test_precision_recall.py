import unittest
from fractions import Fraction
from itertools import combinations, permutations, product

from precision_recall import EXAMPLE, areas, threshold_points, top_k_true_positive_bounds


class PrecisionRecallTest(unittest.TestCase):
    def test_expected_cutoffs_and_areas(self):
        points = threshold_points(EXAMPLE)
        self.assertEqual([point.threshold for point in points], [90, 80, 60, 40, 20, 10])
        self.assertEqual([point.selected for point in points], [1, 4, 5, 6, 7, 8])
        self.assertEqual(
            [(point.precision, point.recall) for point in points[:3]],
            [(Fraction(1), Fraction(1, 3)), (Fraction(1, 2), Fraction(2, 3)),
             (Fraction(3, 5), Fraction(1))],
        )
        self.assertEqual(areas(points), (Fraction(7, 10), Fraction(23, 30)))

    def test_tie_permutations_and_per_row_counterexample(self):
        points = threshold_points(EXAMPLE)
        for tied in permutations(EXAMPLE[1:4]):
            self.assertEqual(threshold_points(EXAMPLE[:1] + tied + EXAMPLE[4:]), points)

        def artificial_row_ap(rows):
            positive_ranks = [rank for rank, row in enumerate(rows, 1) if row[2]]
            return sum(
                Fraction(positives_seen, rank)
                for positives_seen, rank in enumerate(positive_ranks, 1)
            ) / len(positive_ranks)

        self.assertEqual(artificial_row_ap(EXAMPLE), Fraction(13, 15))
        self.assertEqual(
            artificial_row_ap(EXAMPLE[:1] + EXAMPLE[2:4] + EXAMPLE[1:2] + EXAMPLE[4:]),
            Fraction(7, 10),
        )

    def test_all_tied_no_positive_and_invalid_inputs(self):
        self.assertEqual(
            areas(threshold_points([("A", 50, True), ("B", 50, False)]))[0],
            Fraction(1, 2),
        )
        points = threshold_points([("A", 50, False)])
        self.assertIsNone(points[0].recall)
        self.assertIsNone(areas(points))
        with self.assertRaises(ValueError):
            threshold_points([])
        for k in (0, len(EXAMPLE) + 1):
            with self.assertRaises(ValueError):
                top_k_true_positive_bounds(EXAMPLE, k)

    def test_exhaustive_thresholds_and_budget_against_direct_counts(self):
        observations = tuple(product(range(3), (False, True)))
        for entries in product(observations, repeat=4):
            rows = [(str(i), score, label) for i, (score, label) in enumerate(entries)]
            points = threshold_points(rows)
            for point in points:
                selected = [label for _, score, label in rows if score >= point.threshold]
                self.assertEqual((point.selected, point.true_positives),
                                 (len(selected), selected.count(True)))
            for k in range(1, len(rows) + 1):
                choices = list(combinations(rows, k))
                best_score = max(sum(row[1] for row in choice) for choice in choices)
                possible = [
                    sum(row[2] for row in choice)
                    for choice in choices
                    if sum(row[1] for row in choice) == best_score
                ]
                self.assertEqual(top_k_true_positive_bounds(rows, k),
                                 (min(possible), max(possible)))


if __name__ == "__main__":
    unittest.main()
