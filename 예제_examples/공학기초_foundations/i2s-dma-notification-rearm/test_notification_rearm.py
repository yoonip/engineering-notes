import unittest

from notification_rearm import PLACES, POLICIES, run


class NotificationRearmTests(unittest.TestCase):
    def test_publishing_while_notifications_disabled_strands_work_without_recheck(self):
        events = run(POLICIES["arm-only"])
        self.assertEqual(events[1].waiting, 0)
        self.assertEqual(events[2].produced, 3)
        self.assertFalse(events[2].irq_enabled)
        self.assertTrue(events[3].irq_enabled)
        self.assertFalse(events[3].pending_irq)
        self.assertTrue(events[-1].sleeping)
        self.assertEqual(events[-1].delivered, (1000,))
        self.assertEqual(events[-1].waiting, 2)

    def test_software_recheck_finds_work_without_irq(self):
        events = run(POLICIES["arm-recheck"])
        self.assertTrue(events[4].poll_requested)
        self.assertFalse(events[4].pending_irq)
        self.assertFalse(events[-1].sleeping)
        self.assertEqual(events[-1].assertions, 0)
        self.assertEqual(events[-1].delivered, (1000, 1128, 1256))

    def test_late_completion_stays_pending_across_wait_only_if_kept(self):
        kept = run(POLICIES["arm-recheck"], publish_after="recheck")
        dropped = run(POLICIES["recheck-drop-pending"], publish_after="recheck")
        self.assertTrue(kept[4].pending_irq)
        self.assertTrue(dropped[4].pending_irq)
        self.assertTrue(kept[5].pending_irq)
        self.assertFalse(dropped[5].pending_irq)
        self.assertEqual(kept[-1].delivered, (1000, 1128, 1256))
        self.assertEqual(dropped[-1].delivered, (1000,))
        self.assertEqual(dropped[-1].waiting, 2)

    def test_replay_can_raise_irq_for_completions_while_disabled(self):
        events = run(POLICIES["arm-replay"])
        self.assertFalse(events[2].pending_irq)
        self.assertTrue(events[3].pending_irq)
        self.assertEqual(events[-1].assertions, 1)
        self.assertEqual(events[-1].waiting, 0)

    def test_all_arrival_positions_against_independent_truth_table(self):
        outcomes = {
            "arm-only": (True, False, True, True, True),
            "arm-recheck": (True, True, True, True, True),
            "recheck-drop-pending": (True, True, True, False, True),
            "arm-replay": (True, True, True, True, True),
        }
        for name, expected in outcomes.items():
            for position, completes in zip(PLACES, expected, strict=True):
                for blocks in ((99,), (99, 67, 53)):
                    with self.subTest(name=name, position=position, blocks=blocks):
                        end = run(POLICIES[name], publish_after=position, blocks=blocks)[-1]
                        self.assertEqual(end.delivered, (1000, *blocks) if completes else (1000,))
                        self.assertEqual(end.waiting, 0 if completes else len(blocks))

    def test_empty_queue_really_sleeps_and_bad_schedule_is_rejected(self):
        end = run(POLICIES["arm-recheck"], blocks=())[-1]
        self.assertEqual(end.delivered, (1000,))
        self.assertTrue(end.sleeping)
        self.assertEqual(end.waiting, 0)
        self.assertEqual(end.assertions, 0)
        with self.assertRaises(ValueError):
            run(POLICIES["arm-recheck"], publish_after="dispatch")


if __name__ == "__main__":
    unittest.main()
