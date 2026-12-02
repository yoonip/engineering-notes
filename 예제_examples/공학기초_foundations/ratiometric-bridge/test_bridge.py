"""Check bridge and ADC behavior against independent analytic results."""

from fractions import Fraction
import unittest

from bridge import bridge_nodes, bridge_terminal_voltage, ideal_adc_fraction


class BridgeTests(unittest.TestCase):
    def test_balanced_unequal_bridge_has_common_mode(self) -> None:
        left, right = bridge_nodes(5.0, 300.0, 200.0, 450.0, 300.0)
        self.assertAlmostEqual(left - right, 0.0)
        self.assertAlmostEqual((left + right) / 2, 2.0)

    def test_quarter_bridge_output_is_not_exactly_linear(self) -> None:
        left, right = bridge_nodes(5.0, 350.0, 350.7, 350.0, 350.0)
        self.assertAlmostEqual((left - right) / 5.0, float(Fraction(1, 2002)))
        self.assertGreater(abs((left - right) / 5.0 - 0.0005), 4.9e-7)

    def test_full_bridge_nodes_and_polarity(self) -> None:
        left, right = bridge_nodes(5.0, 349.3, 350.7, 350.7, 349.3)
        self.assertAlmostEqual(left, 2.505)
        self.assertAlmostEqual(right, 2.495)
        self.assertAlmostEqual(ideal_adc_fraction(left - right, 5.0, 128), 0.256)
        self.assertAlmostEqual(ideal_adc_fraction(right - left, 5.0, 128), -0.256)

    def test_excitation_error_with_fixed_reference(self) -> None:
        for voltage, expected in ((5.0, 0.256), (4.75, 0.2432), (4.5, 0.2304)):
            with self.subTest(voltage=voltage):
                left, right = bridge_nodes(voltage, 349.3, 350.7, 350.7, 349.3)
                self.assertAlmostEqual(ideal_adc_fraction(left - right, 5.0, 128), expected)

    def test_shared_reference_cancels_excitation_change(self) -> None:
        for voltage in (5.0, 4.75, 4.5):
            with self.subTest(voltage=voltage):
                left, right = bridge_nodes(voltage, 349.3, 350.7, 350.7, 349.3)
                self.assertAlmostEqual(ideal_adc_fraction(left - right, voltage, 128), 0.256)

    def test_local_reference_corrects_excitation_lead_drop(self) -> None:
        self.assertEqual(bridge_terminal_voltage(5.0, 350.0, 0.0), 5.0)
        terminal_v = bridge_terminal_voltage(5.0, 350.0, 3.5)
        self.assertAlmostEqual(terminal_v, float(Fraction(500, 101)))
        left, right = bridge_nodes(terminal_v, 349.3, 350.7, 350.7, 349.3)
        self.assertAlmostEqual(ideal_adc_fraction(left - right, 5.0) * 1000, 200 / 101)
        self.assertAlmostEqual(ideal_adc_fraction(left - right, terminal_v) * 1000, 2.0)

    def test_ideal_full_scale_edges(self) -> None:
        self.assertEqual(ideal_adc_fraction(0.0625, 4.0, 64), 1.0)
        self.assertEqual(ideal_adc_fraction(-0.0625, 4.0, 64), -1.0)
        with self.assertRaisesRegex(ValueError, "out of range"):
            ideal_adc_fraction(0.0626, 4.0, 64)

    def test_nonphysical_inputs_are_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "bridge arms"):
            bridge_nodes(5.0, 0.0, 1.0, 1.0, 1.0)
        with self.assertRaisesRegex(ValueError, "lead resistance"):
            bridge_terminal_voltage(5.0, 350.0, -1.0)
        with self.assertRaisesRegex(ValueError, "ADC reference"):
            ideal_adc_fraction(0.01, 0.0, 128)
        with self.assertRaisesRegex(ValueError, "differential voltage"):
            ideal_adc_fraction(float("nan"), 5.0)
