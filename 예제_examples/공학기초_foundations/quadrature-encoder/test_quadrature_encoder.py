import unittest

from quadrature_encoder import QuadratureDecoder, forward_fixture, rpm, signed_counter_delta, trace_counts


class QuadratureTest(unittest.TestCase):
    def test_all_state_pairs_against_literal_forward_ring(self):
        # Specifications written as ordered A/B strings, independently of the table.
        forward = {("00", "10"), ("10", "11"), ("11", "01"), ("01", "00")}
        reverse = {(next_state, prior) for prior, next_state in forward}
        for prior in ("00", "01", "10", "11"):
            for next_state in ("00", "01", "10", "11"):
                with self.subTest(prior=prior, next_state=next_state):
                    initial, final = trace_counts((int(prior, 2), int(next_state, 2)))
                    direction = (prior, next_state) in forward
                    negative = (prior, next_state) in reverse
                    count = int(direction) - int(negative)
                    expected_x1 = int(prior[0] == "0" and next_state[0] == "1" and direction)
                    expected_x1 -= int(prior[0] == "1" and next_state[0] == "0" and negative)
                    self.assertEqual((initial.x4, initial.invalid, initial.repeated), (0, 0, 0))
                    self.assertEqual(final.x4, count)
                    self.assertEqual(final.x2_a, count if prior[0] != next_state[0] else 0)
                    self.assertEqual(final.x1_a, expected_x1)
                    self.assertEqual(final.invalid, int(prior != next_state and count == 0))
                    self.assertEqual(final.repeated, int(prior == next_state))

    def test_modes_in_both_directions_from_any_phase(self):
        cycle = (0, 2, 3, 1)
        for offset in range(4):
            loop = cycle[offset:] + cycle[:offset] + cycle[offset:offset + 1]
            forward = trace_counts(loop)[-1]
            reverse = trace_counts(reversed(loop))[-1]
            self.assertEqual((forward.x1_a, forward.x2_a, forward.x4), (1, 2, 4))
            self.assertEqual((reverse.x1_a, reverse.x2_a, reverse.x4), (-1, -2, -4))
            self.assertEqual((forward.invalid, reverse.invalid), (0, 0))

    def test_missing_transitions_include_silent_aliases(self):
        observed = forward_fixture()
        cases = [(12, 0, 0), (0, 6, 0), (-4, 0, 0), (0, 0, 3)]
        for interval, expected in enumerate(cases, start=1):
            final = trace_counts(observed[::interval])[-1]
            self.assertEqual((final.x4, final.invalid, final.repeated), expected)

    def test_bounce_returns_to_prior_phase_without_a_diagonal_jump(self):
        trace = trace_counts((0, 2, 0, 2, 3, 1, 0))
        self.assertEqual([sample.x4 for sample in trace], [0, 1, 0, 1, 2, 3, 4])
        self.assertEqual([sample.x1_a for sample in trace], [0, 1, 0, 1, 1, 1, 1])
        self.assertEqual(trace[-1].invalid, 0)

    def test_resync_after_diagonal_and_reject_input_outside_ab(self):
        decoder = QuadratureDecoder()
        self.assertEqual(decoder.sample(0).x4, 0)
        with self.assertRaisesRegex(ValueError, "AB"):
            decoder.sample(4)
        self.assertEqual((decoder.sample(3).x4, decoder.invalid), (0, 1))
        self.assertEqual((decoder.sample(1).x4, decoder.invalid), (1, 1))

    def test_wrap_and_speed(self):
        self.assertEqual(signed_counter_delta(65534, 1, 16), 3)
        self.assertEqual(signed_counter_delta(1, 65534, 16), -3)
        self.assertEqual(signed_counter_delta(27, 27, 16), 0)
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            signed_counter_delta(0, 32768, 16)
        with self.assertRaisesRegex(ValueError, "width"):
            signed_counter_delta(1, 1, 1)
        with self.assertRaisesRegex(ValueError, "fit"):
            signed_counter_delta(0, 65536, 16)
        self.assertEqual(rpm(256, 4096, 0.01), 375.0)
        self.assertEqual(rpm(-256, 4096, 0.01), -375.0)
        with self.assertRaisesRegex(ValueError, "time window"):
            rpm(1, 4096, 0.0)


if __name__ == "__main__":
    unittest.main()
