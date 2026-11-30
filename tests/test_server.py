import http.client
import json
import threading
import unittest

from src.server import ShortenerHTTPServer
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

    def request(self, method, path, body=None):
        connection = http.client.HTTPConnection(self.host, self.port)
        headers = {}
        if body is not None:
            headers["Content-Type"] = "application/json"
        connection.request(method, path, body=body, headers=headers)
        response = connection.getresponse()
        result = response.status, response.getheaders(), response.read()
        connection.close()
        return result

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
