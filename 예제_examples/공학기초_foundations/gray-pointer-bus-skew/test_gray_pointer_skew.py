import itertools
import unittest

from gray_pointer_skew import (
    CASES, PHASES, Change, bad_phases, binary, capture, example, gray, route_changes,
)


class GrayPointerSkewTests(unittest.TestCase):
    def test_cyclic_adjacency_and_decode(self):
        encodings = (0b000, 0b001, 0b011, 0b010, 0b110, 0b111, 0b101, 0b100)
        self.assertEqual(tuple(map(gray, range(8))), encodings)
        self.assertEqual(tuple(map(binary, encodings)), tuple(range(8)))
        for before, after in zip(encodings, (*encodings[1:], encodings[0])):
            self.assertEqual((before ^ after).bit_count(), 1)

    def test_wrong_gray_word_propagates_at_next_receiver_edge(self):
        self.assertEqual(route_changes((1, 2), 8, CASES["reordered"]),
                         [Change(10, 1, 1), Change(14, 0, 1)])
        rows = example(CASES["reordered"], 11)
        self.assertEqual([s.tick for s in rows[:3]], [11, 23, 35])
        self.assertEqual([s.first for s in rows[:3]], [0b010, 0b011, 0b011])
        self.assertEqual([s.second for s in rows[:3]], [0b000, 0b010, 0b011])

    def test_expected_phase_sweep_and_latency_control(self):
        self.assertEqual(bad_phases(CASES["reordered"]), (0.5, 5.5))
        self.assertEqual(bad_phases(CASES["bounded"]), ())
        self.assertEqual(bad_phases(CASES["same_common_delay"]), ())
        self.assertEqual([binary(s.second) for s in example(CASES["bounded"], 11)],
                         [0, 2, 2, 2, 2])
        self.assertEqual([binary(s.second) for s in example(CASES["same_common_delay"], 11)],
                         [0, 0, 1, 2, 2])

    def test_phase_grid_matches_independent_arrival_inequality(self):
        for d0, d1 in itertools.product(range(0, 17, 2), repeat=2):
            for phase in PHASES:
                with self.subTest(d0=d0, d1=d1, phase=phase):
                    lies_between_arrivals = any(8 + d1 < t < d0
                                               for t in (phase, phase + 12, phase + 24))
                    phantom_seen = 0b010 in [s.second for s in example((d0, d1, 0), phase)]
                    self.assertEqual(phantom_seen, lies_between_arrivals)

    def test_simultaneous_arrivals_have_no_idealized_intermediate_word(self):
        events = route_changes((1, 2), 8, (10, 2, 0))
        rows = capture(events, 12, 10, 3)
        self.assertEqual([s.first for s in rows], [0b011, 0b011, 0b011])
        self.assertEqual([s.second for s in rows], [0b000, 0b011, 0b011])

    def test_rejects_bad_parameters(self):
        for args in (((1,), 0, (1,)), ((1,), 5, (-1,)), ((2,), 5, (1,))):
            with self.assertRaises(ValueError):
                route_changes(*args)
        for args in ((0, 0, 1), (10, 10, 1), (10, 0, 0)):
            with self.assertRaises(ValueError):
                capture([], *args)
        for convert in (gray, binary):
            with self.assertRaises(ValueError):
                convert(-1)


if __name__ == "__main__":
    unittest.main()
