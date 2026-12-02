import unittest
from itertools import permutations

from restart_boundary import Mailbox, POLICIES, TAIL, Token, run


class RestartBoundaryTests(unittest.TestCase):
    def test_fixed_trace(self):
        expected = {
            "slot-only": (7000, None, 7128),
            "token-only": (None, 7128, 7128),
            "stop-only": (7000, None, 8000),
            "stop-and-token": (None, 8000, 8000),
        }
        for label, (old, new, buffer) in expected.items():
            with self.subTest(label=label):
                events = run(POLICIES[label])
                self.assertEqual(events[4].returned_frame, old)
                self.assertEqual(events[7].returned_frame, new)
                self.assertEqual(events[7].dma_buffer_first_frame, buffer)

    def test_old_work_is_independent_from_device_stop(self):
        events = run(POLICIES["stop-and-token"])
        self.assertTrue(events[2].old_dma_stopped)
        self.assertEqual(events[3].active_epoch, 8)
        self.assertEqual(events[4].decision, "stale token")
        self.assertEqual(events[4].active_epoch, 8)
        self.assertEqual(events[5].dma_buffer_first_frame, 8000)
        self.assertEqual(events[6].dma_buffer_first_frame, 8000)
        self.assertEqual(events[7].decision, "accepted")

    def test_recheck_after_restart_and_reject_duplicate(self):
        old, new = Token(7, 0), Token(8, 0)
        mailbox = Mailbox(old)
        self.assertEqual(mailbox.active, old)  # A worker could have checked before closing.
        mailbox.retire()
        mailbox.open(new)
        self.assertEqual(mailbox.take(old, 7000, check_token=True), ("stale token", None))
        self.assertEqual(mailbox.take(new, 8000, check_token=True), ("accepted", 8000))
        self.assertEqual(mailbox.take(new, 8000, check_token=True), ("no matching slot", None))

    def test_wrap_within_the_current_epoch_still_checks_sequence(self):
        active = Token(8, 3)
        mailbox = Mailbox(active)
        self.assertEqual(active.slot, Token(8, 0).slot)
        self.assertEqual(mailbox.take(Token(8, 0), 8000, check_token=True),
                         ("stale token", None))
        self.assertEqual(mailbox.active, active)

    def test_interleavings_against_independent_event_order(self):
        examined = 0
        for order in permutations(TAIL):
            new_dma = order.index("new DMA")
            new_work = order.index("new work")
            if new_dma > new_work:
                continue
            examined += 1
            earlier_wrong_completion = order.index("old work") < new_work
            old_write_hits_observation = new_dma < order.index("old pending write") < new_work
            for label, policy in POLICIES.items():
                with self.subTest(label=label, schedule=order):
                    trace = run(policy, order)
                    accepted = [e.returned_frame for e in trace if e.decision == "accepted"]
                    if earlier_wrong_completion and label in ("slot-only", "stop-only"):
                        wanted = 7000
                    elif old_write_hits_observation and label in ("slot-only", "token-only"):
                        wanted = 7128
                    else:
                        wanted = 8000
                    self.assertEqual(accepted, [wanted])
        self.assertEqual(examined, 12)

    def test_bad_schedules_are_rejected(self):
        with self.assertRaises(ValueError):
            run(POLICIES["stop-and-token"], ("new work", "new DMA", "old work", "old pending write"))
        with self.assertRaises(ValueError):
            run(POLICIES["stop-and-token"], TAIL[:-1])


if __name__ == "__main__":
    unittest.main()
