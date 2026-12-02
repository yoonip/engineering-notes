import unittest

from descriptor_order import DATA_FIRST, EARLY_OWN, SCENARIOS, run, visibility_orders


class DescriptorOrderTest(unittest.TestCase):
    def test_own_before_fields_latches_the_old_descriptor(self):
        trace = run(EARLY_OWN, barrier=False, sync_payload=False)
        self.assertEqual(trace[2].latched, ("A", 64))
        self.assertTrue(trace[2].dma_owns)
        self.assertEqual((trace[4].descriptor_address, trace[4].descriptor_frames), ("B", 128))
        self.assertEqual(trace[4].latched, ("A", 64))
        self.assertEqual((trace[5].written, trace[5].ram_a_first, trace[5].ram_b_first),
                         (64, 1000, 20))

    def test_all_visibility_orders_against_literal_oracle(self):
        expected = {
            ("address", "length", "own"): ("B", 128),
            ("length", "address", "own"): ("B", 128),
            ("address", "own", "length"): ("B", 64),
            ("length", "own", "address"): ("A", 128),
            ("own", "length", "address"): ("A", 64),
            ("own", "address", "length"): ("A", 64),
        }
        self.assertEqual(set(visibility_orders(barrier=False)), expected.keys())
        counts = {("A", 64): (64, 0), ("A", 128): (128, 0),
                  ("B", 64): (0, 64), ("B", 128): (0, 128)}
        for order, outcome in expected.items():
            with self.subTest(order=order):
                end = run(order, barrier=False, sync_payload=True)[-1]
                self.assertEqual(end.latched, outcome)
                self.assertEqual((end.ram_a_changed, end.ram_b_changed), counts[outcome])

    def test_barrier_requires_own_to_be_last_but_allows_either_field_order(self):
        allowed = {DATA_FIRST, ("length", "address", "own")}
        self.assertEqual(set(visibility_orders(barrier=True)), allowed)
        for order in visibility_orders(barrier=False):
            if order in allowed:
                self.assertEqual(run(order, barrier=True, sync_payload=True)[-1].latched,
                                 ("B", 128))
            else:
                with self.assertRaisesRegex(ValueError, "barrier contract"):
                    run(order, barrier=True, sync_payload=True)

    def test_cache_sync_and_publication_have_different_observable_effects(self):
        expected = (
            (("A", 64), 1000, 20, 20),
            (("A", 64), 1000, 20, 20),
            (("B", 128), 10, 1000, 20),
            (("B", 128), 10, 1000, 1000),
        )
        for (name, order, barrier, sync), values in zip(SCENARIOS, expected, strict=True):
            with self.subTest(name=name):
                end = run(order, barrier=barrier, sync_payload=sync)[-1]
                self.assertEqual((end.latched, end.ram_a_first, end.ram_b_first, end.cpu_b_read),
                                 values)

    def test_ownership_returns_after_data_write_and_cpu_read_is_later(self):
        trace = run(DATA_FIRST, barrier=True, sync_payload=True)
        self.assertEqual([s.tick for s in trace], list(range(8)))
        self.assertEqual([s.dma_owns for s in trace],
                         [False, False, False, False, True, True, False, False])
        self.assertTrue(all(s.cpu_b_read is None for s in trace[:7]))
        self.assertEqual((trace[4].written, trace[5].written, trace[7].cpu_b_read),
                         (0, 128, 1000))

    def test_incomplete_and_duplicate_schedules_are_rejected(self):
        for order in (("own",), ("address", "own", "own"), ("length", "own", "other")):
            with self.assertRaisesRegex(ValueError, "exactly once"):
                run(order, barrier=False, sync_payload=True)


if __name__ == "__main__":
    unittest.main()
