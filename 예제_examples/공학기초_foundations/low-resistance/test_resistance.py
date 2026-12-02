"""Compare the estimators with independent, hand-calculated fixtures."""

import unittest

from resistance import Reading, delta_milliohms, reversal_milliohms


class ResistanceTests(unittest.TestCase):
    def test_constant_offset_in_captured_pair(self) -> None:
        self.assertAlmostEqual(
            reversal_milliohms(Reading(0, 100, 1040), Reading(10000, -100, -960)),
            10.0,
        )

    def test_linear_drift_biases_pair_but_cancels_in_delta(self) -> None:
        first = Reading(0, 100, 1040)
        middle = Reading(10000, -100, -940)
        last = Reading(20000, 100, 1080)
        self.assertAlmostEqual(reversal_milliohms(first, middle), 9.9)
        self.assertAlmostEqual(delta_milliohms(first, middle, last), 10.0)

    def test_measured_current_amplitudes_need_not_match(self) -> None:
        first = Reading(0, 100, 1040)
        middle = Reading(10000, -95, -890)
        last = Reading(20000, 98, 1060)
        self.assertAlmostEqual(delta_milliohms(first, middle, last), 10.0)
        no_drift_negative = Reading(10000, -95, -910)
        self.assertAlmostEqual(reversal_milliohms(first, no_drift_negative), 10.0)

    def test_curved_drift_produces_residual(self) -> None:
        first = Reading(0, 100, 1040)
        middle = Reading(10000, -100, -940)
        last = Reading(20000, 100, 1110)
        self.assertAlmostEqual(delta_milliohms(first, middle, last), 10.075)

    def test_zero_resistance_can_have_nonzero_raw_voltages(self) -> None:
        first = Reading(0, 100, 40)
        middle = Reading(10000, -100, 60)
        last = Reading(20000, 100, 80)
        self.assertEqual(delta_milliohms(first, middle, last), 0.0)

    def test_invalid_directions_and_dead_current(self) -> None:
        first = Reading(0, 100, 1040)
        middle = Reading(10000, -100, -940)
        with self.assertRaisesRegex(ValueError, "positive then negative"):
            reversal_milliohms(first, Reading(10000, 0, 60))
        with self.assertRaisesRegex(ValueError, "positive, negative, positive"):
            delta_milliohms(first, middle, Reading(20000, -100, -920))

    def test_nonincreasing_or_unequal_time_is_rejected(self) -> None:
        first = Reading(0, 100, 1040)
        middle = Reading(10000, -100, -940)
        with self.assertRaisesRegex(ValueError, "timestamps must increase"):
            reversal_milliohms(first, Reading(0, -100, -960))
        with self.assertRaisesRegex(ValueError, "equal intervals"):
            delta_milliohms(first, middle, Reading(21000, 100, 1082))

    def test_nonfinite_input_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "must be finite"):
            Reading(0, float("nan"), 10)
        with self.assertRaisesRegex(ValueError, "must be finite"):
            Reading(0, 100, float("inf"))

    def test_noninteger_timestamp_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "integer number of microseconds"):
            Reading(0.5, 100, 1040)
