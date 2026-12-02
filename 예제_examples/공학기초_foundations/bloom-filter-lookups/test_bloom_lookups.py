import struct
import unittest
from hashlib import blake2b
from itertools import product

from bloom_lookups import BloomFilter, LookupStats, approximate_fp_rate, compare, synthetic_key


class SmallFilter(BloomFilter):
    POSITIONS = {b"A": (1, 4), b"B": (1, 6), b"C": (4, 6), b"D": (2, 4)}

    def _positions(self, key):
        return iter(self.POSITIONS[key])


class BloomLookupsTest(unittest.TestCase):
    def test_hand_calculated_bit_array_and_lookup_counts(self):
        bloom = SmallFilter(8, 2)
        bloom.add(b"A")
        bloom.add(b"B")
        self.assertEqual(bloom._bits, bytes([0x52]))
        stats = compare({b"A", b"B"}, [b"A", b"B", b"C", b"D"], bloom)
        self.assertEqual(stats, LookupStats(2, 1, 1, 0))
        self.assertEqual(stats.exact_probes_after_filter, 3)
        self.assertEqual(stats.baseline_probes, 4)
        self.assertEqual(stats.measured_fp_rate, 0.5)

    def test_clearing_shared_bits_can_drop_a_different_key(self):
        bloom = SmallFilter(8, 2)
        bloom.add(b"A")
        bloom.add(b"B")
        bloom._bits[0] = 0x40  # Incorrect deletion erased A's bits 1 and 4.
        self.assertFalse(bloom.maybe_contains(b"B"))
        rebuilt = SmallFilter(8, 2)
        rebuilt.add(b"B")
        self.assertTrue(rebuilt.maybe_contains(b"B"))

    def test_published_keys_beyond_the_filter_version_are_not_covered(self):
        bloom = SmallFilter(8, 2)
        bloom.add(b"A")
        self.assertEqual(compare({b"A", b"D"}, [b"D"], bloom), LookupStats(0, 0, 0, 1))
        bloom.add(b"D")
        self.assertEqual(compare({b"A", b"D"}, [b"D"], bloom), LookupStats(1, 0, 0, 0))

    def test_byte_array_matches_an_independent_set_of_positions(self):
        bloom = BloomFilter(13, 3)

        def positions(key):
            return {
                int(blake2b(key, digest_size=8, person=struct.pack(">Q", j)).hexdigest(), 16) % 13
                for j in range(3)
            }

        members = (b"xy", b"ab", b"uv")
        active_bits = set().union(*(positions(key) for key in members))
        for key in members:
            bloom.add(key)
            bloom.add(key)  # A repeated insertion should set exactly the same bits.
        self.assertEqual(bloom.bit_array_bytes, 2)
        self.assertEqual(bloom.set_bits, len(active_bits))
        for query in (*members, b"", b"AA", b"x", b"r", b"ab\x00"):
            self.assertEqual(bloom.maybe_contains(query), positions(query) <= active_bits)

    def test_probability_is_an_approximation_and_validates_inputs(self):
        draws = list(product(range(2), repeat=2))
        exact = sum(set(query) <= set(writes) for writes in draws for query in draws) / 16
        self.assertEqual(exact, 0.625)
        self.assertAlmostEqual(approximate_fp_rate(2, 2, 1), 0.5625)
        self.assertEqual(approximate_fp_rate(8, 2, 0), 0)
        self.assertEqual(approximate_fp_rate(1, 2, 9), 1)
        self.assertIsNone(compare(set(), [], BloomFilter(8, 2)).measured_fp_rate)
        with self.assertRaises(ValueError):
            BloomFilter(0, 1)
        with self.assertRaises(ValueError):
            BloomFilter(2, 0)
        with self.assertRaises(ValueError):
            approximate_fp_rate(8, 2, -1)

    def test_fixed_lookup_workload_matches_known_outcomes(self):
        bloom = BloomFilter(20_480, 7)
        members = {synthetic_key(2 * index) for index in range(2048)}
        for key in members:
            bloom.add(key)
        self.assertTrue(all(bloom.maybe_contains(key) for key in members))
        missing = [synthetic_key(2 * index + 1) for index in range(20_000)]
        hits = [synthetic_key(2 * index) for index in range(0, 2048, 4)]
        self.assertEqual(compare(members, (*missing, *hits), bloom), LookupStats(512, 158, 19_842, 0))


if __name__ == "__main__":
    unittest.main()
