"""Fixed expectations, exhaustive byte cases and limit checks for the model."""

from fractions import Fraction as Q
import unittest

from uart_sampling import CASES, Case, character_bits, receive, stop_window_ratios


class UartSamplingTests(unittest.TestCase):
    def test_wire_bits_lsb_first_even_parity_and_stop(self):
        self.assertEqual(character_bits(0xA7, True), (0, 1, 1, 1, 0, 0, 1, 0, 1, 1, 1))
        self.assertEqual(character_bits(0x55, False), (0, 1, 0, 1, 0, 1, 0, 1, 0, 1))

    def test_all_bytes_match_at_equal_baud(self):
        for parity in (False, True):
            for phase in (Q(0), Q(15, 16)):
                for value in range(256):
                    observed = receive(Case("all", value, edge_ticks=phase, even_parity=parity))
                    self.assertEqual(observed.value, value)
                    self.assertTrue(observed.valid_start)
                    self.assertFalse(observed.framing_error)
                    self.assertFalse(observed.parity_error)

    def test_literal_case_expectations(self):
        expected = (
            (0x55, 9, False, False), (0x55, 9, False, False),
            (0x55, 10, True, False), (0x55, 10, False, False),
            (0x55, 8, True, False), (0x25, 8, False, False),
            (0xA7, 10, False, True), (0xA3, 10, False, False),
        )
        for case, answer in zip(CASES, expected, strict=True):
            with self.subTest(case=case.label):
                observed = receive(case)
                self.assertEqual((observed.value, observed.samples[-1].wire_cell,
                                  observed.framing_error, observed.parity_error), answer)

    def test_exact_boundary_and_next_start(self):
        on_start_of_stop = receive(Case("first stop instant", ratio=Q(19, 18)))
        self.assertEqual(on_start_of_stop.samples[-1].time, 9)
        self.assertFalse(on_start_of_stop.framing_error)
        earlier = receive(Case("just before stop", ratio=Q(1056, 1000)))
        self.assertEqual(earlier.samples[-1].wire_cell, 8)
        self.assertTrue(earlier.framing_error)

        on_next_start = receive(Case("first instant of next start", ratio=Q(19, 20)))
        self.assertEqual(on_next_start.samples[-1].time, 10)
        self.assertTrue(on_next_start.framing_error)
        earlier = receive(Case("just before next start", ratio=Q(951, 1000)))
        self.assertEqual(earlier.samples[-1].wire_cell, 9)
        self.assertFalse(earlier.framing_error)

    def test_boundary_depends_on_phase_and_frame_length(self):
        self.assertEqual(stop_window_ratios(), (Q(153, 160), Q(19, 18)))
        self.assertEqual(stop_window_ratios(even_parity=True), (Q(169, 176), Q(21, 20)))
        self.assertEqual(stop_window_ratios(guard=Q(1, 4)), (Q(51, 52), Q(38, 37)))
        self.assertEqual(stop_window_ratios(samples_per_bit=8), (Q(77, 80), Q(19, 18)))
        phase = Q(3, 4)
        normal = receive(Case("normal", edge_ticks=phase))
        fewer_ticks = receive(Case("8x", edge_ticks=phase, samples_per_bit=8))
        self.assertEqual(fewer_ticks.samples[-1].time - normal.samples[-1].time, Q(3, 64))

        late_8n1 = receive(Case("8N1 still on stop", value=0, ratio=Q(959, 1000),
                               edge_ticks=Q(15, 16)))
        late_8e1 = receive(Case("8E1 on next start", value=0, ratio=Q(959, 1000),
                               edge_ticks=Q(15, 16), even_parity=True))
        self.assertFalse(late_8n1.framing_error)
        self.assertTrue(late_8e1.framing_error)

    def test_bad_settings_are_rejected(self):
        for bad_case in (Case("rate", ratio=Q(0)), Case("phase", edge_ticks=Q(1)),
                         Case("phase", edge_ticks=-Q(1, 16)), Case("sample clock", samples_per_bit=4),
                         Case("byte", value=256), Case("flip index", flips=(9,))):
            with self.subTest(case=bad_case.label), self.assertRaises(ValueError):
                receive(bad_case)


if __name__ == "__main__":
    unittest.main()
