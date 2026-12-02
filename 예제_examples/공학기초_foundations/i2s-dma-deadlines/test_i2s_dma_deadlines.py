import unittest

from i2s_dma_deadlines import Notice, OwnedReceiver, ReceiveRing, frame_ids


class ReceiveRingTest(unittest.TestCase):
    def test_notice_order_and_deadline(self):
        ring = ReceiveRing()
        notices = ring.advance_to(512)
        observed = [(n.flag, n.half, n.completed_at, n.reuse_at) for n in notices]
        self.assertEqual(observed, [
            ("HT", 0, 128, 256),
            ("TC", 1, 256, 384),
            ("HT", 0, 384, 512),
            ("TC", 1, 512, 640),
        ])

    def test_alias_is_read_only_but_dma_changes_it(self):
        ring = ReceiveRing()
        (event,) = ring.advance_to(128)
        alias = ring.borrow_unsafe(event)
        expected = list(range(128))
        self.assertTrue(alias.readonly)
        self.assertEqual(len(alias), 1024)
        self.assertEqual(bytes(alias[:16]), bytes.fromhex(
            "00 01 00 00 00 FF FF FF 00 02 00 00 00 FE FF FF"
        ))
        ring.advance_to(256)
        self.assertEqual(frame_ids(alias), expected)
        ring.advance_to(259)
        self.assertEqual(frame_ids(alias), [256, 257, 258] + expected[3:])
        ring.advance_to(384)
        self.assertEqual(frame_ids(alias), list(range(256, 384)))

    def test_reserve_allows_before_reuse_and_rejects_at_boundary(self):
        ring = ReceiveRing(half_frames=4)
        handoff = OwnedReceiver(queue_blocks=1, copy_budget=1)
        late = OwnedReceiver(queue_blocks=1, copy_budget=1)
        exact = OwnedReceiver(queue_blocks=1)
        (event,) = ring.advance_to(6)
        self.assertTrue(handoff.on_notice(ring, event))
        ring.advance_to(7)
        self.assertFalse(late.on_notice(ring, event))
        ring.advance_to(8)
        self.assertFalse(exact.on_notice(ring, event))
        self.assertEqual((late.reuse_misses, exact.reuse_misses), (1, 1))
        ring.advance_to(30)
        self.assertEqual(frame_ids(handoff.blocks[0].data), [0, 1, 2, 3])

    def test_writing_a_again_does_not_change_b(self):
        ring = ReceiveRing(half_frames=4)
        first, second = ring.advance_to(8)
        a = ring.borrow_unsafe(first)
        b = ring.borrow_unsafe(second)
        self.assertEqual(frame_ids(b), [4, 5, 6, 7])
        ring.advance_to(9)
        self.assertEqual(frame_ids(a), [8, 1, 2, 3])
        self.assertEqual(frame_ids(b), [4, 5, 6, 7])

    def test_queue_overflow_drops_new_block_not_old_copy(self):
        ring = ReceiveRing(half_frames=2)
        receiver = OwnedReceiver(queue_blocks=1)
        (first,) = ring.advance_to(2)
        self.assertTrue(receiver.on_notice(ring, first))
        (second,) = ring.advance_to(4)
        self.assertFalse(receiver.on_notice(ring, second))
        self.assertEqual(receiver.queue_drops, 1)
        self.assertEqual(receiver.missing_notices, 0)
        self.assertEqual(frame_ids(receiver.blocks.popleft().data), [0, 1])
        (third,) = ring.advance_to(6)
        self.assertTrue(receiver.on_notice(ring, third))
        self.assertEqual(receiver.blocks[0].sequence, 2)
        self.assertEqual(frame_ids(receiver.blocks[0].data), [4, 5])

    def test_gap_duplicate_and_expired_notice_are_distinct(self):
        ring = ReceiveRing(half_frames=2)
        receiver = OwnedReceiver(queue_blocks=3)
        (first,) = ring.advance_to(2)
        self.assertTrue(receiver.on_notice(ring, first))
        self.assertFalse(receiver.on_notice(ring, first))
        _second, third = ring.advance_to(6)
        ring.advance_to(8)
        self.assertFalse(receiver.on_notice(ring, third))
        self.assertEqual((receiver.missing_notices, receiver.old_notices,
                          receiver.reuse_misses, receiver.queue_drops),
                         (1, 1, 1, 0))

    def test_invalid_model_inputs(self):
        with self.assertRaises(ValueError):
            ReceiveRing(half_frames=0)
        with self.assertRaises(ValueError):
            OwnedReceiver(queue_blocks=0)
        ring = ReceiveRing(half_frames=2)
        with self.assertRaises(ValueError):
            OwnedReceiver(queue_blocks=1).on_notice(ring, Notice(0, 2))
        ring.advance_to(1)
        with self.assertRaises(ValueError):
            ring.advance_to(0)


if __name__ == "__main__":
    unittest.main()
