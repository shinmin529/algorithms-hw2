import unittest

from src.base62 import decode, encode


class Base62Tests(unittest.TestCase):
    def test_encode_zero_and_alphabet_boundaries(self):
        self.assertEqual(encode(0), "0")
        self.assertEqual(encode(61), "Z")
        self.assertEqual(encode(62), "10")

    def test_encode_and_decode_round_trip(self):
        values = [1, 9, 10, 35, 36, 61, 62, 63, 3843, 3844, 10**30]

        for value in values:
            with self.subTest(value=value):
                self.assertEqual(decode(encode(value)), value)

    def test_encode_rejects_negative_and_non_integer_inputs(self):
        with self.assertRaises(ValueError):
            encode(-1)
        with self.assertRaises(TypeError):
            encode(1.5)

    def test_decode_rejects_characters_outside_the_alphabet(self):
        with self.assertRaises(ValueError):
            decode("0!")

    def test_decode_rejects_empty_and_non_string_inputs(self):
        for value in ("", None, 123):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    decode(value)


if __name__ == "__main__":
    unittest.main()
