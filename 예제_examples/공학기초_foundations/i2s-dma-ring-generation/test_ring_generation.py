import unittest

from ring_generation import Completion, Mode, ReceiveRing, phase, ready, run_case


def schedules(limit: int, depth: int, sent: int = 0,
              completed: int = 0, consumed: int = 0):
    """Generate legal orders from counts, independently of the indexed ring."""
    if consumed == limit:
        yield ()
    if sent < limit and sent - consumed < depth:
        for tail in schedules(limit, depth, sent + 1, completed, consumed):
            yield ("submit", *tail)
    if completed < sent:
        for tail in schedules(limit, depth, sent, completed + 1, consumed):
            yield ("complete", *tail)
    if consumed < completed:
        for tail in schedules(limit, depth, sent, completed, consumed + 1):
            yield ("consume", *tail)


class RingGenerationTest(unittest.TestCase):
    def test_old_done_is_wrong_and_loses_the_new_completion(self):
        events = run_case(Mode.DONE_ONLY)
        self.assertEqual(events[10].head_before, 3)
        self.assertEqual(events[10].target_index, 0)
        self.assertEqual(events[10].slot0_generation, 0)
        self.assertEqual(events[10].returned_first_frame_id, 1000)
        self.assertEqual(events[10].head_after, 4)
        self.assertEqual(events[12].slot0_first_frame_id, 1384)
        self.assertIsNone(events[12].returned_first_frame_id)

    def test_both_tags_wait_then_return_the_new_completion(self):
        for mode in (Mode.GENERATION, Mode.PHASE):
            with self.subTest(mode=mode):
                events = run_case(mode)
                self.assertEqual(events[8].returned_first_frame_id, 1256)
                self.assertEqual(events[10].expected_generation, 1)
                self.assertTrue(events[10].slot0_done)
                self.assertIsNone(events[10].returned_first_frame_id)
                self.assertEqual(events[10].head_after, 3)
                self.assertEqual(events[12].returned_first_frame_id, 1384)
                self.assertEqual(events[12].head_after, 4)

    def test_ring_full_and_empty_leave_the_head_in_place(self):
        ring = ReceiveRing(2, Mode.GENERATION)
        self.assertIsNone(ring.poll())
        with self.assertRaises(RuntimeError):
            ring.complete(0)
        self.assertTrue(ring.submit())
        self.assertTrue(ring.submit())
        self.assertFalse(ring.submit())
        self.assertIsNone(ring.poll())
        ring.complete(100)
        self.assertFalse(ring.submit())
        self.assertEqual(ring.poll(), Completion(0, 100))
        self.assertTrue(ring.submit())
        self.assertIsNone(ring.poll())
        self.assertEqual(ring.head, 1)
        with self.assertRaises(ValueError):
            ReceiveRing(0, Mode.GENERATION)

    def test_one_slot_wraps_repeatedly(self):
        ids = (41, 42, 43, 44)
        for mode in (Mode.GENERATION, Mode.PHASE):
            ring = ReceiveRing(1, mode)
            for generation, marker in enumerate(ids):
                self.assertTrue(ring.submit())
                self.assertIsNone(ring.poll())
                ring.complete(marker)
                self.assertEqual(ring.poll(), Completion(generation, marker))

    def test_a_one_bit_phase_repeats_in_two_turns(self):
        old = Completion(0, 1000)
        self.assertEqual([phase(n) for n in range(4)], [1, 0, 1, 0])
        self.assertFalse(ready(old, 1, Mode.PHASE))
        self.assertTrue(ready(old, 2, Mode.PHASE))
        self.assertFalse(ready(old, 2, Mode.GENERATION))

    def test_all_bounded_schedules_against_fifo_order(self):
        markers = (73, 15, 92, 46, 28)
        orders = list(schedules(len(markers), 2))
        self.assertEqual(len(orders), len(set(orders)))
        for mode in (Mode.GENERATION, Mode.PHASE):
            for schedule in orders:
                with self.subTest(mode=mode, schedule=schedule):
                    ring = ReceiveRing(2, mode)
                    complete, consume = 0, 0
                    for action in schedule:
                        if complete == consume:
                            self.assertIsNone(ring.poll())
                            self.assertEqual(ring.head, consume)
                        if action == "submit":
                            self.assertTrue(ring.submit())
                        elif action == "complete":
                            ring.complete(markers[complete])
                            complete += 1
                        else:
                            record = ring.poll()
                            self.assertEqual(record.first_frame_id, markers[consume])
                            consume += 1
                    self.assertEqual(ring.head, len(markers))
                    self.assertIsNone(ring.poll())


if __name__ == "__main__":
    unittest.main()
