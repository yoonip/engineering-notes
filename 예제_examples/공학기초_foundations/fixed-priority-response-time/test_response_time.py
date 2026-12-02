import unittest

from response_time import (
    DEADLINE,
    HIGHER,
    TARGET_EXECUTION,
    TARGET_PERIOD,
    Interferer,
    phase_sweep,
    response_steps,
    simulate,
)


class ResponseTimeTests(unittest.TestCase):
    def test_synchronous_schedule_matches_hand_timed_cpu(self) -> None:
        trace = simulate(4, 2, HIGHER, (0, 0), 14)
        expected = ("H1", "H2", "H2", "L-lock", "L-lock", "H1", "Target",
                    "H2", "H2", "Target", "H1", "Target", "Target")
        self.assertEqual(tuple(row.running for row in trace), expected)
        self.assertEqual(trace[0].released, ("H1", "H2"))
        self.assertEqual(trace[7].released, ("H2",))
        self.assertEqual(trace[11].target_left, 1)
        self.assertEqual(trace[12].target_left, 0)

    def test_fixed_points_and_offset_sweep(self) -> None:
        expected = {
            2: (6, 10, 12, 13, 13),
            1: (5, 8, 11, 12, 12),
            0: (4, 7, 8, 10, 10),
        }
        for blocking, candidates in expected.items():
            with self.subTest(blocking=blocking):
                steps = response_steps(TARGET_EXECUTION, blocking, HIGHER, TARGET_PERIOD)
                self.assertEqual(steps, candidates)
                outcomes = dict(phase_sweep(blocking))
                self.assertEqual(len(outcomes), 35)
                self.assertNotIn(None, outcomes.values())
                self.assertEqual(max(outcomes.values()), candidates[-1])
                self.assertEqual(outcomes[(0, 0)], candidates[-1])
                misses = sum(response > DEADLINE for response in outcomes.values())
                self.assertEqual(misses, 6 if blocking == 2 else 0)

    def test_period_boundary_excludes_release_exactly_at_finish(self) -> None:
        trace = simulate(4, 0, HIGHER, (0, 0), 14)
        self.assertEqual(trace[-1].time + 1, 10)
        self.assertEqual(trace[-1].running, "Target")
        self.assertEqual(sum("H1" in row.released for row in trace), 2)

    def test_deadline_inclusive_and_nonconvergent_cutoff(self) -> None:
        self.assertEqual(response_steps(4, 2, HIGHER, DEADLINE), (6, 10, 12, 13))
        self.assertEqual(response_steps(4, 1, HIGHER, DEADLINE), (5, 8, 11, 12, 12))
        saturated = (Interferer("Busy", 1, 1),)
        self.assertEqual(response_steps(2, 0, saturated, 5), (2, 4, 6))
        trace = simulate(2, 0, saturated, (0,), 5)
        self.assertEqual(trace[-1].target_left, 2)

    def test_uncontended_and_invalid_inputs(self) -> None:
        self.assertEqual(response_steps(3, 0, (), 3), (3, 3))
        self.assertEqual(len(simulate(3, 0, (), (), 3)), 3)
        self.assertEqual(response_steps(7, 2, (), 8), (9,))
        with self.assertRaises(ValueError):
            simulate(4, 1, HIGHER, (5, 0), 14)
        with self.assertRaises(ValueError):
            simulate(4, 1, HIGHER, (0,), 14)
        with self.assertRaises(ValueError):
            response_steps(1, -1, HIGHER, 14)
        with self.assertRaises(ValueError):
            Interferer("Invalid", 0, 1)


if __name__ == "__main__":
    unittest.main()
