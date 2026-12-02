import unittest

from cache_mshr import Request, fixture, simulate


class CacheMSHRTest(unittest.TestCase):
    def setUp(self) -> None:
        self.requests, self.memory, self.resident = fixture()

    def run_model(self, requests=None, **options):
        return simulate(self.requests if requests is None else requests,
                        self.memory, self.resident, **options)

    @staticmethod
    def responses(result):
        return [(r.cycle, r.tag, r.value) for r in result.responses]

    def test_blocking_schedule(self):
        actual = self.run_model(blocking=True, entries=1)
        self.assertEqual(self.responses(actual), [
            (6, "A0", 0), (12, "B0", 64), (13, "A1", 8),
            (14, "H", 132), (20, "C", 192),
        ])
        self.assertEqual(actual.fetches, [(0, 0x1000), (6, 0x2000), (14, 0x4000)])
        self.assertEqual(actual.peak_entries, 1)

    def test_two_entries_hit_and_merge_while_both_entries_occupied(self):
        actual = self.run_model()
        self.assertEqual(self.responses(actual), [
            (4, "H", 132), (6, "A0", 0), (6, "A1", 8), (7, "B0", 64), (12, "C", 192),
        ])
        self.assertEqual(actual.fetches, [(0, 0x1000), (1, 0x2000), (6, 0x4000)])
        self.assertEqual(actual.peak_entries, 2)
        self.assertEqual([(l.cycle, l.tag, l.result) for l in actual.lookups], [
            (0, "A0", "miss"), (1, "B0", "miss"), (2, "A1", "merge"), (3, "H", "hit"),
            (4, "C", "entry-full"), (5, "C", "entry-full"), (6, "C", "miss"),
        ])

    def test_one_entry_still_allows_hits_under_miss(self):
        actual = self.run_model(entries=1)
        self.assertEqual(self.responses(actual), [
            (6, "A0", 0), (8, "A1", 8), (9, "H", 132), (12, "B0", 64), (18, "C", 192),
        ])
        self.assertEqual(actual.fetches, [(0, 0x1000), (6, 0x2000), (12, 0x4000)])

    def test_full_target_list_stalls_head_even_with_an_empty_entry(self):
        actual = self.run_model([
            Request(0, "miss", 0x1000), Request(1, "same-line", 0x103F),
            Request(2, "resident", 0x3004),
        ], targets_per_entry=1)
        self.assertEqual(self.responses(actual), [
            (6, "miss", 0), (7, "same-line", 63), (8, "resident", 132),
        ])
        self.assertEqual([(l.cycle, l.tag) for l in actual.lookups if l.result == "target-full"],
                         [(i, "same-line") for i in range(1, 6)])
        self.assertEqual(actual.fetches, [(0, 0x1000)])
        self.assertEqual(actual.peak_entries, 1)

    def test_line_boundary_and_fill_before_lookup(self):
        self.memory[0x1040] = bytes([255]) * 64
        actual = self.run_model([
            Request(0, "old", 0x1000), Request(6, "last-byte", 0x103F),
            Request(6, "next-line-first-byte", 0x1040),
        ])
        self.assertEqual(self.responses(actual), [
            (6, "old", 0), (7, "last-byte", 63), (13, "next-line-first-byte", 255),
        ])
        self.assertEqual(actual.fetches, [(0, 0x1000), (7, 0x1040)])

    def test_empty_and_invalid_workloads(self):
        actual = self.run_model([])
        self.assertEqual((actual.lookups, actual.responses, actual.fetches, actual.peak_entries),
                         ([], [], [], 0))
        with self.assertRaisesRegex(ValueError, "positive"):
            self.run_model(entries=0)
        with self.assertRaisesRegex(ValueError, "nondecreasing"):
            self.run_model([Request(1, "later", 0x1000), Request(0, "earlier", 0x2000)])
        with self.assertRaisesRegex(ValueError, "aligned"):
            simulate([], {0x1001: bytes(64)})
        with self.assertRaisesRegex(ValueError, "must address"):
            self.run_model([Request(0, "missing", 0x5000)])


if __name__ == "__main__":
    unittest.main()
