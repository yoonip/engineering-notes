import unittest

from ecc_interleaving import CODEWORD_BITS, PAYLOAD, burst, placement, simulate


class InterleavingTests(unittest.TestCase):
    def test_maps_are_bijections(self):
        for count in (1, 3, 4, 8):
            slots = {(word, bit) for word in range(count) for bit in range(CODEWORD_BITS)}
            for interleaved in (False, True):
                actual = placement(count, interleaved=interleaved)
                self.assertEqual(len(actual), count * 13)
                self.assertEqual(set(actual), slots)

    def test_worked_example_and_adjacent_lengths(self):
        straight = burst(PAYLOAD, 11, 4, interleaved=False)
        self.assertEqual(straight.flips, (2, 2, 0, 0))
        self.assertEqual(tuple(item.status for item in straight.decoded),
                         ("uncorrectable", "uncorrectable", "clean", "clean"))
        self.assertEqual(tuple(item.data for item in straight.decoded), (None, None, 0x3C, 0xFF))

        striped = burst(PAYLOAD, 11, 4, interleaved=True)
        self.assertEqual(striped.flips, (1, 1, 1, 1))
        self.assertEqual(tuple(item.corrected_position for item in striped.decoded), (4, 4, 4, 3))
        self.assertEqual(tuple(item.data for item in striped.decoded), (0x00, 0xA5, 0x3C, 0xFF))

        five = burst(PAYLOAD, 11, 5, interleaved=True)
        self.assertEqual(five.flips, (1, 1, 1, 2))
        self.assertIsNone(five.decoded[3].data)
        self.assertEqual(burst(PAYLOAD, 11, 8, interleaved=True).flips, (2, 2, 2, 2))

    def test_all_intervals_against_independent_counts(self):
        count = len(PAYLOAD)
        cases = 0
        for start in range(52):
            for stop in range(start + 1, 53):
                cases += 1
                width = stop - start
                consecutive = tuple(max(0, min(stop, 13 * (word + 1)) - max(start, 13 * word))
                                    for word in range(count))
                # Count positions congruent to word with a floor difference on [start, stop).
                interleaved = tuple((stop - 1 - word) // count - (start - 1 - word) // count
                                    for word in range(count))
                for flag, expected in ((False, consecutive), (True, interleaved)):
                    with self.subTest(start=start, width=width, interleaved=flag):
                        result = burst(PAYLOAD, start, width, interleaved=flag)
                        self.assertEqual(result.flips, expected)
                        for original, bit_count, decoded in zip(PAYLOAD, expected, result.decoded):
                            if bit_count <= 1:
                                self.assertEqual(decoded.status, ("clean", "corrected")[bit_count])
                                self.assertEqual(decoded.data, original)
                            elif bit_count == 2:
                                self.assertEqual(decoded.status, "uncorrectable")
                                self.assertIsNone(decoded.data)
        self.assertEqual(cases, 1_378)

    def test_contiguous_bound_at_multiple_depths(self):
        for depth in (1, 2, 3, 4, 8):
            data = tuple(range(depth))
            for width, expected in ((depth, 1), (depth + 1, 2),
                                    (2 * depth, 2), (2 * depth + 1, 3)):
                for start in range(CODEWORD_BITS * depth - width + 1):
                    with self.subTest(depth=depth, width=width, start=start):
                        counts = burst(data, start, width, interleaved=True).flips
                        self.assertEqual(max(counts), expected)

    def test_sparse_cells_and_clean_data(self):
        clean = simulate(PAYLOAD, (), interleaved=True)
        self.assertEqual(tuple(item.data for item in clean.decoded), PAYLOAD)
        spaced = simulate(PAYLOAD, (1, 5), interleaved=True)
        self.assertEqual(spaced.flips, (0, 2, 0, 0))
        self.assertEqual(spaced.decoded[1].status, "uncorrectable")

    def test_invalid_cells_and_bursts_are_rejected(self):
        for cells in ((-1,), (52,), (0, 0), (True,)):
            with self.assertRaises(ValueError):
                simulate(PAYLOAD, cells, interleaved=True)
        for start, width in ((-1, 1), (51, 2), (0, 0)):
            with self.assertRaises(ValueError):
                burst(PAYLOAD, start, width, interleaved=True)
        with self.assertRaises(ValueError):
            placement(0, interleaved=True)


if __name__ == "__main__":
    unittest.main()
