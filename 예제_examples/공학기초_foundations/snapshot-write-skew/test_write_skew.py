from itertools import permutations
import unittest

from write_skew import Row, Schedule, SerializationFailure


class ScheduleTests(unittest.TestCase):
    def test_disjoint_snapshot_writes_can_break_coverage(self):
        schedule = Schedule()
        first = schedule.begin(validate_reads=False)
        second = schedule.begin(validate_reads=False)
        self.assertEqual(first.request_leave("A"), (2, True))
        self.assertEqual(second.request_leave("B"), (2, True))
        first.commit()
        self.assertEqual(schedule.coverage(), 1)
        second.commit()
        self.assertEqual(schedule.rows, {"A": Row(False, 1), "B": Row(False, 1)})
        self.assertEqual(schedule.coverage(), 0)

    def test_second_snapshot_write_to_same_row_is_rejected(self):
        schedule = Schedule()
        first = schedule.begin(validate_reads=False)
        second = schedule.begin(validate_reads=False)
        self.assertEqual(first.request_leave("A"), (2, True))
        self.assertEqual(second.request_leave("A"), (2, True))
        first.commit()
        with self.assertRaisesRegex(SerializationFailure, "row A") as raised:
            second.commit()
        self.assertEqual(raised.exception.sqlstate, "40001")
        self.assertEqual(schedule.rows, {"A": Row(False, 1), "B": Row(True, 0)})

    def test_failed_transaction_has_no_effect_and_retry_reads_again(self):
        for first_person, second_person in (("A", "B"), ("B", "A")):
            with self.subTest(first=first_person):
                schedule = Schedule()
                first = schedule.begin(validate_reads=True)
                second = schedule.begin(validate_reads=True)
                self.assertEqual(first.request_leave(first_person), (2, True))
                self.assertEqual(second.request_leave(second_person), (2, True))
                first.commit()
                with self.assertRaisesRegex(SerializationFailure, f"row {first_person}"):
                    second.commit()
                self.assertEqual(schedule.rows[second_person], Row(True, 0))
                with self.assertRaisesRegex(RuntimeError, "closed"):
                    second.request_leave(second_person)

                retry = schedule.begin(validate_reads=True)
                self.assertEqual(retry.request_leave(second_person), (1, False))
                retry.commit()
                self.assertEqual(schedule.rows[first_person], Row(False, 1))
                self.assertEqual(schedule.rows[second_person], Row(True, 0))

    def test_every_valid_interleaving_of_the_two_requests(self):
        events = ("begin A", "read A", "commit A", "begin B", "read B", "commit B")
        schedules_seen = 0
        zero_coverage = {False: 0, True: 0}
        for order in permutations(events):
            if not all(
                order.index(f"begin {person}")
                < order.index(f"read {person}")
                < order.index(f"commit {person}")
                for person in ("A", "B")
            ):
                continue
            schedules_seen += 1
            overlap = all(
                order.index(f"begin {person}") < order.index(f"commit {other}")
                for person, other in (("A", "B"), ("B", "A"))
            )
            for validate_reads in (False, True):
                with self.subTest(order=order, validate_reads=validate_reads):
                    schedule = Schedule()
                    sessions = {}
                    failures = 0
                    for event in order:
                        action, person = event.split()
                        if action == "begin":
                            sessions[person] = schedule.begin(validate_reads=validate_reads)
                        elif action == "read":
                            sessions[person].request_leave(person)
                        else:
                            try:
                                sessions[person].commit()
                            except SerializationFailure:
                                failures += 1

                    expected_coverage = 0 if overlap and not validate_reads else 1
                    self.assertEqual(schedule.coverage(), expected_coverage)
                    self.assertEqual(failures, int(overlap and validate_reads))
                    zero_coverage[validate_reads] += int(schedule.coverage() == 0)

        self.assertEqual(schedules_seen, 20)
        self.assertEqual(zero_coverage, {False: 18, True: 0})


if __name__ == "__main__":
    unittest.main()
