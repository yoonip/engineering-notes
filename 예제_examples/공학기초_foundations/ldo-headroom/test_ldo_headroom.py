import math
import unittest
from fractions import Fraction

from ldo_headroom import (
    LdoModel,
    MODEL,
    continuous_load_limit,
    junction_temperature,
    power_loss,
    ripple_cycle,
    static_output,
)


class LdoHeadroomTests(unittest.TestCase):
    def test_static_dropout_moves_with_load(self):
        for vin, load, expected in (
            (3.70, 0.20, 3.30),
            (3.46, 0.20, 3.30),
            (3.43, 0.20, 3.27),
            (3.43, 0.10, 3.30),
            (3.43, 0.30, 3.19),
            (0.0, 0.20, 0.0),
        ):
            with self.subTest(vin=vin, load=load):
                self.assertAlmostEqual(static_output(MODEL, vin, load), expected)

    def test_fixed_psrr_converts_voltage_ratio(self):
        for db, expected_vpp in ((20.0, 0.01), (40.0, 0.001), (60.0, 0.0001)):
            with self.subTest(db=db):
                points = ripple_cycle(MODEL, 3.70, 0.05, 0.20, db)
                out_v = [point.output_v for point in points]
                self.assertAlmostEqual(max(out_v) - min(out_v), expected_vpp)
                self.assertFalse(any(point.dropout for point in points))

    def test_ripple_trough_crosses_the_static_knee(self):
        self.assertEqual(static_output(MODEL, 3.48, 0.20), 3.30)
        points = ripple_cycle(MODEL, 3.48, 0.05, 0.20, 40.0, samples=4)
        for point, expected in zip(points, (3.30, 3.3005, 3.30, 3.27, 3.30)):
            self.assertAlmostEqual(point.output_v, expected)
        self.assertEqual([point.dropout for point in points], [False, False, False, True, False])
        self.assertAlmostEqual(points[3].phase_s, 0.75e-5)

    def test_heat_matches_independent_input_output_power(self):
        cases = (
            ("4.0", "0.20", "66.232"),
            ("5.5", "0.20", "90.244"),
            ("5.5", "0.30", "107.844"),
        )
        output_v = Fraction("3.30")
        for vin, load, tj in cases:
            with self.subTest(vin=vin, load=load):
                source_w = Fraction(vin) * (Fraction(load) + Fraction("0.0001"))
                delivered_w = output_v * Fraction(load)
                loss = power_loss(MODEL, float(vin), float(output_v), float(load))
                self.assertAlmostEqual(loss, float(source_w - delivered_w))
                self.assertAlmostEqual(junction_temperature(MODEL, 55.0, loss), float(tj))

    def test_continuous_limit_at_each_constraint(self):
        self.assertEqual(continuous_load_limit(MODEL, 3.30, 55, 100), 0)
        self.assertAlmostEqual(continuous_load_limit(MODEL, 3.46, 55, 100), 0.20)
        self.assertAlmostEqual(continuous_load_limit(MODEL, 4.0, 55, 100), 0.30)
        limits = (
            (55, Fraction("0.56195") / Fraction("2.2")),
            (75, Fraction("0.31195") / Fraction("2.2")),
        )
        for ambient, expected in limits:
            with self.subTest(ambient=ambient):
                cap = continuous_load_limit(MODEL, 5.5, ambient, 100)
                self.assertAlmostEqual(cap, float(expected))
                self.assertAlmostEqual(junction_temperature(
                    MODEL, ambient, power_loss(MODEL, 5.5, 3.3, cap)), 100)
        self.assertEqual(continuous_load_limit(MODEL, 5.5, 101, 100), 0)

    def test_input_domain_checks(self):
        with self.assertRaises(ValueError):
            LdoModel(3.3, 0.0, 0.0, 80.0, 0.3)
        with self.assertRaises(ValueError):
            static_output(MODEL, math.nan, 0.2)
        with self.assertRaises(ValueError):
            ripple_cycle(MODEL, 3.7, 0.05, 0.2, 40.0, samples=5)
        with self.assertRaises(ValueError):
            power_loss(MODEL, 3.2, 3.3, 0.2)


if __name__ == "__main__":
    unittest.main()
