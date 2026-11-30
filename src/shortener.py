from urllib.parse import urlsplit

from src.base62 import decode, encode
from src.hash_table import HashTable, LinearProbingHashTable


class URLShortener:
    def __init__(self, strategy="chaining"):
        if strategy == "chaining":
            table_class = HashTable
        elif strategy == "linear_probing":
            table_class = LinearProbingHashTable
        else:
            raise ValueError(f"Unsupported hash table strategy: {strategy!r}")

        self._url_to_code = table_class()
        self._code_to_url = table_class()
        self._next_id = 1

    def shorten(self, url):
        self._validate_url(url)

        try:
            return self._url_to_code.get(url)
        except KeyError:
            pass

        code = encode(self._next_id)
        self._next_id += 1
        self._url_to_code.put(url, code)
        self._code_to_url.put(code, url)
        return code

    def expand(self, code):
        try:
            decode(code)
        except ValueError as error:
            raise ValueError("Invalid Base62 code") from error

        try:
            return self._code_to_url.get(code)
        except KeyError as error:
            raise ValueError("Unknown short code") from error

    @staticmethod
    def _validate_url(url):
        if not isinstance(url, str) or not url or any(
            character.isspace() for character in url
        ):
            raise ValueError("URL must be a non-empty URL without whitespace")

        try:
            parsed = urlsplit(url)
            hostname = parsed.hostname
            parsed.port
        except ValueError as error:
            raise ValueError("Malformed URL") from error

        if parsed.scheme not in ("http", "https") or not hostname:
            raise ValueError("URL must use http or https and include a hostname")
