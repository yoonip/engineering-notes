import unittest

from shared_cache_line import (
    ISOLATED, SHARED, Layout, Memory, Owner, ReceiveHalf, encode, observe
)


class SharedCacheLineTest(unittest.TestCase):
    def test_shared_invalidate_discards_cpu_counter(self):
        trace = observe("shared-invalidate")
        self.assertEqual((trace[4].pcm_ram, trace[4].counter_cpu_visible), (256, 9))
        last = trace[-1]
        self.assertEqual((last.pcm_ram, last.pcm_cpu_read), (256, 256))
        self.assertEqual((last.counter_ram, last.counter_cpu_visible), (7, 7))

    def test_shared_writeback_restores_old_audio_from_cache(self):
        trace = observe("shared-writeback")
        self.assertEqual(trace[4].pcm_ram, 256)
        self.assertEqual(trace[5].pcm_ram, 16)
        last = trace[-1]
        self.assertEqual((last.pcm_ram, last.pcm_cpu_read), (16, 16))
        self.assertEqual((last.counter_ram, last.counter_cpu_visible), (9, 9))

    def test_aligned_storage_still_needs_handoff(self):
        bad = observe("isolated-early-read")[-1]
        self.assertEqual((bad.pcm_ram, bad.pcm_cpu_read, bad.counter_cpu_visible), (256, 16, 9))
        good = observe("isolated-handoff")
        self.assertEqual([row.owner for row in good],
                         ["CPU", "DEVICE", "DEVICE", "DEVICE", "DONE", "CPU", "CPU"])
        last = good[-1]
        self.assertEqual((last.pcm_ram, last.pcm_cpu_read, last.counter_cpu_visible), (256, 256, 9))
        self.assertEqual(last.counter_ram, 7)

    def test_whole_line_isolation_checks_start_end_and_neighbours(self):
        self.assertFalse(SHARED.isolates_lines())
        self.assertTrue(ISOLATED.isolates_lines())
        self.assertFalse(Layout(pcm=8, valid=24, reserved=32, counter=48).isolates_lines())
        self.assertFalse(Layout(pcm=0, valid=24, reserved=32, counter=28).isolates_lines())
        self.assertTrue(Layout(pcm=32, valid=24, reserved=32, counter=28).isolates_lines())
        self.assertFalse(Layout(pcm=32, valid=24, reserved=32, counter=30).isolates_lines())
        with self.assertRaisesRegex(ValueError, "whole cache lines"):
            ReceiveHalf(Memory(SHARED), SHARED)

    def test_maintenance_rounds_both_ends(self):
        memory = Memory(ISOLATED)
        memory.cache_read(0, 64)
        memory.maintain(31, 2, writeback=False)
        self.assertEqual(memory.lines, {})
        memory.cache_read(0, 64)
        memory.maintain(0, 32, writeback=False)
        self.assertEqual(set(memory.lines), {32})
        memory.maintain(32, 0, writeback=False)
        self.assertEqual(set(memory.lines), {32})

    def test_guard_rejects_early_and_repeated_actions(self):
        half = ReceiveHalf(Memory(ISOLATED), ISOLATED)
        self.assertEqual(half.owner, Owner.CPU)
        half.give_to_device()
        with self.assertRaisesRegex(RuntimeError, "expected CPU"):
            half.read_pcm()
        with self.assertRaisesRegex(RuntimeError, "expected CPU"):
            half.give_to_device()
        with self.assertRaisesRegex(RuntimeError, "expected DONE"):
            half.acquire_for_cpu()
        with self.assertRaisesRegex(RuntimeError, "not filled"):
            half.complete()
        with self.assertRaisesRegex(ValueError, "complete device transfer"):
            half.fill(b"\x00" * 8)
        half.fill(encode((256, 257, 258)))
        with self.assertRaisesRegex(ValueError, "complete device transfer"):
            half.fill(encode((256, 257, 258)))
        half.complete()
        with self.assertRaisesRegex(RuntimeError, "expected CPU"):
            half.read_pcm()
        with self.assertRaisesRegex(RuntimeError, "expected DEVICE"):
            half.fill(encode((256, 257, 258)))
        half.acquire_for_cpu()
        self.assertEqual(
            half.read_pcm()[:8], bytes.fromhex("00 00 01 00 00 00 FF FF")
        )

    def test_rearm_does_not_expose_previous_audio(self):
        memory = Memory(ISOLATED)
        half = ReceiveHalf(memory, ISOLATED)
        for frame in (256, 512):
            half.give_to_device()
            half.fill(encode((frame, frame + 1, frame + 2)))
            half.complete()
            half.acquire_for_cpu()
            first = int.from_bytes(half.read_pcm()[:4], "little", signed=True)
            self.assertEqual(first, frame * 256)

    def test_later_metadata_writeback_leaves_all_audio_bytes_intact(self):
        memory = Memory(ISOLATED)
        half = ReceiveHalf(memory, ISOLATED)
        half.give_to_device()
        memory.cache_write(32, b"\x09\x00\x00\x00")
        half.fill(encode((256, 257, 258)))
        half.complete()
        half.acquire_for_cpu()
        memory.maintain(32, 4, writeback=True)
        expected = bytes.fromhex(
            "00 00 01 00 00 00 FF FF  00 01 01 00 00 FF FE FF  00 02 01 00 00 FE FE FF"
        )
        self.assertEqual(memory.ram[:32], expected + bytes(8))
        self.assertEqual(memory.ram[32:36], b"\x09\x00\x00\x00")
        self.assertEqual(half.read_pcm(), expected)


if __name__ == "__main__":
    unittest.main()
