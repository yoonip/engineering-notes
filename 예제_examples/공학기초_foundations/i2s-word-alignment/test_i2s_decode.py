import tempfile
import unittest
from pathlib import Path

from i2s_decode import decode_frames, example_capture, read_capture


# Manually written samples, including the left LSB at the right WS transition.
FULL_SLOT = read_capture(Path(__file__).with_name("four-bit-capture.csv"))


class I2SDecodeTest(unittest.TestCase):
    def test_manual_full_slot_at_transition(self):
        options = {"slot_bits": 4, "word_bits": 4}
        self.assertEqual(decode_frames(FULL_SLOT, **options), [(7, -8)])
        self.assertEqual(decode_frames(FULL_SLOT, **options, msb_delay=0), [(3, -4)])

    def test_true_left_justified_sample(self):
        capture = [
            (1, 0), (0, 1), (0, 1), (0, 1), (0, 0),
            (1, 0), (1, 0), (1, 1), (1, 0), (0, 0),
        ]
        self.assertEqual(
            decode_frames(capture, slot_bits=4, word_bits=4, msb_delay=0), [(-2, 2)]
        )

    def test_24_bit_sign_and_padding(self):
        expected = [(8_388_607, -8_388_608), (-1, 0)]
        words = tuple(value for frame in expected for value in frame)
        for pad in (0, 1):
            self.assertEqual(decode_frames(example_capture(words, padding=pad)), expected)
        self.assertEqual(
            decode_frames(example_capture(words), msb_delay=0),
            [(4_194_303, 4_194_304), (8_388_607, 0)],
        )

    def test_start_and_end_inside_a_slot(self):
        capture = example_capture([10, 11, 20, 21, 30, 31])
        self.assertEqual(decode_frames(capture[5:-2]), [(20, 21)])
        self.assertEqual(decode_frames(FULL_SLOT[:-1], slot_bits=4, word_bits=4), [])

    def test_invalid_slot_bit_or_settings(self):
        short = FULL_SLOT[:7] + FULL_SLOT[8:]
        with self.assertRaisesRegex(ValueError, "3 clocks in slot, expected 4"):
            decode_frames(short, slot_bits=4, word_bits=4)
        with self.assertRaisesRegex(ValueError, "must be 0 or 1"):
            decode_frames(FULL_SLOT + [(2, 0)], slot_bits=4, word_bits=4)
        with self.assertRaisesRegex(ValueError, "word_bits"):
            decode_frames(FULL_SLOT, slot_bits=4, word_bits=5)

    def test_all_8_bit_words_under_four_slot_and_padding_choices(self):
        signed_values = tuple(range(-128, 128))
        words = tuple(sample for value in signed_values for sample in (value, -1 - value))
        expected = [(value, -1 - value) for value in signed_values]
        for slot_bits in (8, 9, 12, 16):
            for padding in (0, 1):
                options = {"slot_bits": slot_bits, "word_bits": 8}
                capture = example_capture(words, **options, padding=padding)
                self.assertEqual(decode_frames(capture, **options), expected)

    def test_csv_edge_numbers(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "capture.csv"
            path.write_text("edge,ws,sd\n4,1,0\n5,0,1\n", encoding="utf-8")
            self.assertEqual(read_capture(path), [(1, 0), (0, 1)])
            path.write_text("edge,ws,sd\n4,1,0\n6,0,1\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "must be consecutive"):
                read_capture(path)


if __name__ == "__main__":
    unittest.main()
