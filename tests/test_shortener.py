import unittest

from src.hash_table import HashTable, LinearProbingHashTable
from src.shortener import URLShortener


class URLShortenerTests(unittest.TestCase):
    def setUp(self):
        self.shortener = URLShortener()

    def test_shortens_and_expands_using_sequential_base62_ids(self):
        first_url = "https://example.com/path?query=value"
        second_url = "http://example.org/"

        first_code = self.shortener.shorten(first_url)
        second_code = self.shortener.shorten(second_url)

        self.assertEqual(first_code, "1")
        self.assertEqual(second_code, "2")
        self.assertEqual(self.shortener.expand(first_code), first_url)
        self.assertEqual(self.shortener.expand(second_code), second_url)

    def test_default_strategy_uses_separate_chaining(self):
        shortener = URLShortener()

        self.assertIsInstance(shortener._url_to_code, HashTable)
        self.assertIsInstance(shortener._code_to_url, HashTable)

    def test_both_strategies_shorten_and_expand_identically(self):
        url = "https://example.com/path?query=value"
        another_url = "http://example.org/"

        for strategy, table_class in (
            ("chaining", HashTable),
            ("linear_probing", LinearProbingHashTable),
        ):
            with self.subTest(strategy=strategy):
                shortener = URLShortener(strategy=strategy)

                self.assertIsInstance(shortener._url_to_code, table_class)
                self.assertIsInstance(shortener._code_to_url, table_class)
                first_code = shortener.shorten(url)
                self.assertEqual(first_code, "1")
                self.assertEqual(shortener.shorten(url), first_code)
                second_code = shortener.shorten(another_url)
                self.assertEqual(second_code, "2")
                self.assertEqual(shortener.expand(first_code), url)
                self.assertEqual(shortener.expand(second_code), another_url)

    def test_rejects_unsupported_strategy(self):
        with self.assertRaisesRegex(ValueError, "Unsupported hash table strategy"):
            URLShortener(strategy="unknown")

    def test_repeated_url_returns_its_original_code(self):
        url = "https://example.com/"

        first_code = self.shortener.shorten(url)
        repeated_code = self.shortener.shorten(url)
        next_code = self.shortener.shorten("https://another.example/")

        self.assertEqual(repeated_code, first_code)
        self.assertEqual(next_code, "2")

    def test_rejects_invalid_urls(self):
        invalid_urls = [
            "",
            "   ",
            "ftp://example.com/",
            "https:///missing-host",
            "https://example.com/contains space",
            "http://[invalid-ipv6/",
        ]

        for url in invalid_urls:
            with self.subTest(url=url):
                with self.assertRaises(ValueError):
                    self.shortener.shorten(url)

    def test_expand_rejects_malformed_and_unknown_codes(self):
        for code in ("", "not-valid!"):
            with self.subTest(code=code):
                with self.assertRaises(ValueError):
                    self.shortener.expand(code)

        with self.assertRaises(ValueError):
            self.shortener.expand("z")


if __name__ == "__main__":
    unittest.main()
