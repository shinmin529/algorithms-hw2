import http.client
import json
import threading
import unittest
from html import unescape
from unittest.mock import patch
from urllib.parse import urlencode

from src.server import ShortenerHTTPServer, main
from src.hash_table import LinearProbingHashTable
from src.shortener import URLShortener


class ServerTests(unittest.TestCase):
    def setUp(self):
        self.server = ShortenerHTTPServer(
            ("127.0.0.1", 0),
            URLShortener(),
        )
        self.thread = threading.Thread(target=self.server.serve_forever)
        self.thread.start()
        self.host, self.port = self.server.server_address

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()

    def request(self, method, path, body=None, headers=None):
        connection = http.client.HTTPConnection(self.host, self.port)
        request_headers = headers or {}
        if body is not None and "Content-Type" not in request_headers:
            request_headers = dict(request_headers)
            request_headers["Content-Type"] = "application/json"
        connection.request(method, path, body=body, headers=request_headers)
        response = connection.getresponse()
        result = response.status, response.getheaders(), response.read()
        connection.close()
        return result

    def test_homepage_displays_url_input_form(self):
        status, headers, body = self.request("GET", "/")

        self.assertEqual(status, 200)
        self.assertIn("text/html", dict(headers)["Content-Type"])
        page = unescape(body.decode("utf-8"))
        self.assertIn("<form", page)
        self.assertIn('action="/"', page)
        self.assertIn('method="post"', page)
        self.assertIn('type="url"', page)
        self.assertIn('name="url"', page)

    def test_posting_form_displays_the_short_link_result(self):
        url = "https://example.com/from-form"
        status, headers, body = self.request(
            "POST",
            "/",
            urlencode({"url": url}),
            {"Content-Type": "application/x-www-form-urlencoded"},
        )

        self.assertEqual(status, 200)
        self.assertIn("text/html", dict(headers)["Content-Type"])
        page = unescape(body.decode("utf-8"))
        self.assertIn("http://localhost:8000/1", page)

    def test_table_displays_buckets_chains_nodes_and_horner_trace(self):
        urls = (
            "https://example.com/a",
            "https://example.com/i",
        )
        for url in urls:
            status, _, _ = self.request(
                "POST",
                "/api/shorten",
                json.dumps({"url": url}),
            )
            self.assertEqual(status, 201)

        status, headers, body = self.request("GET", "/table")

        self.assertEqual(status, 200)
        self.assertIn("text/html", dict(headers)["Content-Type"])
        page = unescape(body.decode("utf-8"))

        bucket = 0
        for character in urls[0]:
            bucket = (31 * bucket + ord(character)) % 8
        self.assertIn(f"Bucket {bucket}", page)
        self.assertIn("→", page)
        self.assertRegex(page, r"h\s*=\s*\(31\s*\*\s*h\s*\+\s*ord\(")
        for code, url in zip(("1", "2"), urls):
            with self.subTest(url=url):
                self.assertIn(url, page)
                self.assertIn(code, page)
                self.assertIn(f"http://localhost:8000/{code}", page)
                for character in url:
                    self.assertIn(f"ord('{character}')", page)
        self.assertIn(f"Final bucket: {bucket}", page)

    def test_linear_probing_table_displays_slots_paths_tombstones_and_escaped_keys(self):
        self.server.shortener = URLShortener(strategy="linear_probing")
        urls = (
            "https://example.com/a",
            "https://example.com/i",
            "https://example.com/<script>alert(1)</script>",
        )
        for url in urls:
            status, _, _ = self.request(
                "POST",
                "/api/shorten",
                json.dumps({"url": url}),
            )
            self.assertEqual(status, 201)

        table = self.server.shortener._url_to_code
        self.assertIsInstance(table, LinearProbingHashTable)
        home_index = table._index_for(urls[0])
        self.assertEqual(home_index, table._index_for(urls[1]))
        table.delete(urls[0])

        status, headers, body = self.request("GET", "/table")

        self.assertEqual(status, 200)
        self.assertIn("text/html", dict(headers)["Content-Type"])
        page = body.decode("utf-8")
        self.assertIn("Linear probing hash table", page)
        self.assertIn("Slot index", page)
        self.assertIn("Home index", page)
        self.assertIn("Probe path", page)
        self.assertIn(
            f"Deleted (tombstone)</td>",
            page,
        )
        self.assertIn(
            f"{home_index} → {(home_index + 1) % table.capacity}",
            page,
        )
        self.assertIn("Empty", page)
        self.assertIn("&lt;script&gt;", page)
        self.assertNotIn("<script>alert", page)

    def test_main_selects_strategy_and_defaults_to_chaining(self):
        for arguments, strategy in (
            ([], "chaining"),
            (["--strategy", "linear_probing"], "linear_probing"),
        ):
            with self.subTest(strategy=strategy):
                with (
                    patch("sys.argv", ["server.py", *arguments]),
                    patch("src.server.URLShortener") as shortener_class,
                    patch("src.server.ShortenerHTTPServer") as server_class,
                ):
                    main()

                shortener_class.assert_called_once_with(strategy=strategy)
                server_class.assert_called_once_with(
                    ("127.0.0.1", 8000),
                    shortener_class.return_value,
                )

    def test_post_uses_forwarded_host_and_protocol_for_short_link(self):
        status, _, body = self.request(
            "POST",
            "/api/shorten",
            json.dumps({"url": "https://example.com/proxied"}),
            {
                "X-Forwarded-Host": "my-space-8000.app.github.dev",
                "X-Forwarded-Proto": "https",
            },
        )

        self.assertEqual(status, 201)
        self.assertEqual(
            json.loads(body)["short_url"],
            "https://my-space-8000.app.github.dev/1",
        )

    def test_post_shorten_returns_created_json_and_get_redirects(self):
        url = "https://example.com/a?b=c"
        status, headers, body = self.request(
            "POST",
            "/api/shorten",
            json.dumps({"url": url}),
        )

        self.assertEqual(status, 201)
        payload = json.loads(body)
        self.assertEqual(payload["code"], "1")
        self.assertEqual(payload["short_url"], "http://localhost:8000/1")

        status, headers, body = self.request("GET", "/1")
        self.assertEqual(status, 302)
        self.assertEqual(dict(headers)["Location"], url)
        self.assertEqual(body, b"")

    def test_post_rejects_invalid_json_missing_url_and_invalid_url(self):
        invalid_bodies = [
            "{",
            json.dumps({}),
            json.dumps({"url": "ftp://example.com/"}),
        ]

        for body in invalid_bodies:
            with self.subTest(body=body):
                status, _, _ = self.request(
                    "POST",
                    "/api/shorten",
                    body,
                )
                self.assertEqual(status, 400)

    def test_get_rejects_malformed_code(self):
        status, _, _ = self.request("GET", "/invalid!")

        self.assertEqual(status, 400)

    def test_get_returns_not_found_for_unknown_valid_code(self):
        status, _, _ = self.request("GET", "/z")

        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main()
