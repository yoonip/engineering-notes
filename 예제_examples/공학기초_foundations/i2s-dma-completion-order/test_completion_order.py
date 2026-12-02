import unittest

from completion_order import CASES, frame_count, run


class CompletionOrderTest(unittest.TestCase):
    def test_expected_four_outcomes(self):
        expected = {
            "old-length": (512, tuple(range(1000, 1064))),
            "old-pcm": (896, (20,) * 112),
            "correct": (896, tuple(range(1000, 1112))),
            "early-done": (512, (20,) * 64),
        }
        for name, barrier, sync, fault in CASES:
            with self.subTest(name=name):
                _, result = run(read_barrier=barrier, sync=sync, early_done=fault)
                self.assertEqual((result.length_bytes, result.frames), expected[name])

    def test_cpu_consumes_only_after_observed_done(self):
        for _, barrier, sync, fault in CASES:
            trace, _ = run(read_barrier=barrier, sync=sync, early_done=fault)
            seen = next(e.tick for e in trace if e.done)
            taken = next(e.tick for e in trace if e.cpu_length_bytes is not None)
            self.assertLess(seen, taken)
            self.assertEqual((seen, taken), (2, 3) if fault else (4, 5))

    def test_faulty_device_updates_memory_after_the_cpu_snapshot(self):
        trace, result = run(read_barrier=True, sync=True, early_done=True)
        self.assertEqual((trace[3].length_visible, trace[3].ram_first), (512, 20))
        self.assertEqual((trace[5].length_visible, trace[5].ram_first), (896, 1000))
        self.assertEqual(result.frames, (20,) * 64)

    def test_valid_payload_stops_at_actual_length(self):
        _, result = run(read_barrier=True, sync=True, frames=1)
        self.assertEqual((result.length_bytes, result.frames), (8, (1000,)))
        _, empty = run(read_barrier=True, sync=True, frames=0)
        self.assertEqual((empty.length_bytes, empty.frames), (0, ()))
        _, full = run(read_barrier=True, sync=True, frames=128)
        self.assertEqual((len(full.frames), full.frames[-1]), (128, 1127))

    def test_invalid_lengths_fail_before_use(self):
        for size in (-8, 7, 1017, 1032):
            with self.assertRaisesRegex(ValueError, "actual length"):
                frame_count(size, 1024)
        with self.assertRaisesRegex(ValueError, "capacity"):
            frame_count(0, 1023)
        with self.assertRaisesRegex(ValueError, "actual length"):
            run(read_barrier=True, sync=True, frames=129)


if __name__ == "__main__":
    unittest.main()
