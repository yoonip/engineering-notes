import unittest
from dataclasses import replace
from fractions import Fraction

from kelvin_resistance import Fixture, Reading, Tap, reverse


class KelvinResistanceTest(unittest.TestCase):
    def test_hand_calculated_node_voltages_and_raw_readings(self):
        fixture = Fixture()
        self.assertEqual(fixture.node_voltages_uv(100), (11000, 6500, 6400, 5600, 5500, 0))
        self.assertEqual(fixture.read(Tap.INSTRUMENT, 100, 60), Reading(100, 11060))
        self.assertEqual(fixture.read(Tap.PCB_PADS, 100, 60), Reading(100, 1060))
        self.assertEqual(fixture.read(Tap.ELEMENT, 100, 60), Reading(100, 860))
        self.assertEqual(fixture.read(Tap.ELEMENT, -100, 60), Reading(-100, -740))

    def test_force_leads_only_appear_at_instrument_terminals(self):
        altered = replace(Fixture(), force_left_mohm=90, force_right_mohm=80)
        self.assertEqual(altered.read(Tap.INSTRUMENT, 100, 0).voltage_uv, 18000)
        self.assertEqual(altered.read(Tap.PCB_PADS, 100, 0).voltage_uv, 1000)
        self.assertEqual(altered.read(Tap.ELEMENT, 100, 0).voltage_uv, 800)

    def test_reversal_preserves_the_resistance_of_each_sense_span(self):
        fixture = Fixture()
        for tap, expected in ((Tap.INSTRUMENT, 110), (Tap.PCB_PADS, 10), (Tap.ELEMENT, 8)):
            for plus, minus in ((100, -100), (100, -92), (5, -7)):
                for offset in (-17, 0, 60):
                    readings = fixture.read(tap, plus, offset), fixture.read(tap, minus, offset)
                    self.assertEqual(reverse(*readings), (expected, offset))

    def test_bypass_passes_kcl_but_hides_the_outer_pad_error(self):
        fixture = replace(Fixture(), bypass_mohm=24)
        plus = fixture.read(Tap.ELEMENT, 100, 0)
        self.assertEqual(plus.voltage_uv, 600)
        self.assertEqual(Fraction(600, 8) + Fraction(600, 24), 100)
        self.assertEqual(fixture.read(Tap.PCB_PADS, 100, 0).voltage_uv, 800)
        outer = fixture.read(Tap.PCB_PADS, 100, 60), fixture.read(Tap.PCB_PADS, -100, 60)
        self.assertEqual(reverse(*outer), (8, 60))

    def test_offset_drift_and_unequal_actuated_current(self):
        unequal = Reading(100, 860), Reading(-92, -676)
        self.assertEqual(reverse(*unequal), (8, 60))
        self.assertEqual(Fraction(860 - (-676), 200), Fraction(192, 25))
        self.assertEqual(reverse(Reading(100, 860), Reading(-100, -720))[0], Fraction(79, 10))

    def test_reject_invalid_fixture_and_reversal(self):
        with self.assertRaises(ValueError):
            Fixture(bypass_mohm=0)
        with self.assertRaises(ValueError):
            Fixture(force_left_mohm=-1)
        with self.assertRaises(ValueError):
            reverse(Reading(0, 0), Reading(-100, 0))
        with self.assertRaises(ValueError):
            reverse(Reading(100, 0), Reading(100, 0))


if __name__ == "__main__":
    unittest.main()
