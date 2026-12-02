import unittest

from i2s_dma_cache import ReadCache, mismatch, observe


INTENDED = tuple(range(256, 384))
OLD_CPU = tuple(range(128))
PARTIALLY_REPLACED = (512, 513, 514) + tuple(range(259, 384))


class I2SDMACacheTest(unittest.TestCase):
    def test_stale_cache_in_read_window(self):
        actual = observe(400)
        self.assertTrue(actual.within_read_window)
        self.assertEqual(actual.expected, INTENDED)
        self.assertEqual(actual.cpu_before, OLD_CPU)
        self.assertEqual(actual.ram, INTENDED)
        self.assertEqual(actual.cpu_after, INTENDED)

    def test_cold_cache_in_read_window(self):
        actual = observe(400, prime="cold")
        self.assertEqual((actual.cpu_before, actual.ram, actual.cpu_after), (INTENDED,) * 3)

    def test_read_window_boundary_before_first_write(self):
        self.assertTrue(observe(384).within_read_window)
        self.assertTrue(observe(511).within_read_window)
        exact = observe(512, prime="requested")
        self.assertFalse(exact.within_read_window)
        self.assertEqual(exact.ram, INTENDED)
        first_write = observe(513, prime="requested")
        self.assertEqual(first_write.ram, (512,) + tuple(range(257, 384)))

    def test_overwrite_can_be_hidden_by_warm_cache(self):
        actual = observe(515, prime="requested")
        self.assertFalse(actual.within_read_window)
        self.assertEqual(actual.cpu_before, INTENDED)
        self.assertEqual(actual.ram, PARTIALLY_REPLACED)
        self.assertEqual(actual.cpu_after, PARTIALLY_REPLACED)
        self.assertEqual(mismatch(actual.cpu_after, INTENDED), 3)

    def test_old_cache_and_reuse_in_same_snapshot(self):
        actual = observe(515)
        self.assertEqual(actual.cpu_before, OLD_CPU)
        self.assertEqual(actual.cpu_after, PARTIALLY_REPLACED)
        self.assertEqual(mismatch(actual.cpu_before, INTENDED), 128)
        self.assertEqual(mismatch(actual.cpu_after, INTENDED), 3)

    def test_full_overwrite(self):
        actual = observe(640, prime="cold")
        replaced = tuple(range(512, 640))
        self.assertEqual((actual.cpu_before, actual.ram, actual.cpu_after), (replaced,) * 3)

    def test_cache_invalidation_touches_only_requested_lines(self):
        ram = bytearray(range(64))
        cache = ReadCache(memoryview(ram))
        self.assertEqual(cache.read(), bytes(range(64)))
        ram[:] = b"\xaa" * 64
        cache.invalidate(0, 32)
        self.assertEqual(cache.read(), b"\xaa" * 32 + bytes(range(32, 64)))
        cache.invalidate(32, 32)
        self.assertEqual(cache.read(), b"\xaa" * 64)
        with self.assertRaisesRegex(ValueError, "boundaries"):
            cache.invalidate(8, 32)
        with self.assertRaisesRegex(ValueError, "outside"):
            cache.invalidate(32, 64)

    def test_unsupported_snapshot_range(self):
        with self.assertRaisesRegex(ValueError, "completion"):
            observe(383)
        with self.assertRaisesRegex(ValueError, "reuse"):
            observe(641)
        with self.assertRaisesRegex(ValueError, "prime"):
            observe(400, prime="none")


if __name__ == "__main__":
    unittest.main()
