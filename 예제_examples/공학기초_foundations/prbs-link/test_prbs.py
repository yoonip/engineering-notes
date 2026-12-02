"""Check synthetic link results against serial recurrence and fixed arithmetic."""

import unittest

from prbs import LinkComparison, compare, exact_training_phase, prbs7, zero_error_upper_bound


def golden_sequence(length: int) -> tuple[int, ...]:
    """Independent chronological recurrence with no register or bit masks."""
    bits = [1] * 7
    for index in range(7, length):
        bits.append((bits[index - 6] + bits[index - 7]) % 2)
    return tuple(bits[:length])


class PrbsTests(unittest.TestCase):
    def test_fixed_prefix_and_shift_direction(self) -> None:
        self.assertEqual("".join(map(str, prbs7(21))), "111111100000010000011")
        self.assertEqual(prbs7(8, seed=0x40), (1, 0, 0, 0, 0, 0, 0, 1))

    def test_two_cycles_match_independent_recurrence(self) -> None:
        uut = prbs7(254)
        self.assertEqual(uut, golden_sequence(254))
        self.assertEqual(uut[:127], uut[127:])
        self.assertEqual(sum(uut[:127]), 64)
        windows = {uut[start:start + 7] for start in range(127)}
        self.assertEqual(len(windows), 127)
        self.assertNotIn((0,) * 7, windows)

    def test_training_is_separate_from_measurement(self) -> None:
        golden = golden_sequence(254)
        training = golden[53:69]
        phase = exact_training_phase(training)
        self.assertEqual(phase, 53)
        self.assertEqual(compare(golden[69:196], [True] * 127, (phase + 16) % 127),
                         LinkComparison(127, 0, 0))

    def test_training_with_no_candidate_does_not_lock(self) -> None:
        self.assertIsNone(exact_training_phase([0] * 16))
        with self.assertRaisesRegex(ValueError, "at least 16"):
            exact_training_phase([1] * 15)

    def test_single_flip_with_declared_alignment(self) -> None:
        received = list(golden_sequence(127))
        received[33] ^= 1
        self.assertEqual(compare(received, [True] * 127, 0), LinkComparison(127, 1, 0))
        self.assertAlmostEqual(compare(received, [True] * 127, 0).ber, 1 / 127)

    def test_one_bit_phase_difference_causes_64_mismatches(self) -> None:
        received = golden_sequence(128)[1:]
        self.assertEqual(compare(received, [True] * 127, 0), LinkComparison(127, 64, 0))
        self.assertEqual(compare(received, [True] * 127, 1), LinkComparison(127, 0, 0))

    def test_masked_slots_still_advance_expected_phase(self) -> None:
        golden = golden_sequence(127)
        received = list(golden)
        received[6] ^= 1              # excluded slot
        received[109] ^= 1            # retained bit error
        validity = [index != 6 for index in range(127)]
        self.assertEqual(compare(received, validity, 0), LinkComparison(126, 1, 1))

    def test_no_alignment_or_no_valid_slots_yields_no_ber(self) -> None:
        captured = golden_sequence(23)
        for phase, validity in ((None, [True] * 23), (0, [False] * 23)):
            with self.subTest(phase=phase):
                result = compare(captured, validity, phase)
                self.assertEqual(result, LinkComparison(0, 0, 23))
                self.assertIsNone(result.ber)

    def test_zero_error_bound_simple_and_large_cases(self) -> None:
        self.assertAlmostEqual(zero_error_upper_bound(3, 0.125), 0.5)
        self.assertAlmostEqual(zero_error_upper_bound(2_400_000_000_000), 1.24822e-12,
                               delta=1e-17)
        with self.assertRaisesRegex(ValueError, "at least one"):
            zero_error_upper_bound(0)

    def test_invalid_seed_capture_and_phase_raise(self) -> None:
        with self.assertRaisesRegex(ValueError, "nonzero"):
            prbs7(3, 0)
        with self.assertRaisesRegex(ValueError, "equal lengths"):
            compare([1, 0], [True], 0)
        with self.assertRaisesRegex(ValueError, "only bits"):
            compare([2], [True], 0)
        with self.assertRaisesRegex(ValueError, "0..126"):
            compare([1], [True], 127)
