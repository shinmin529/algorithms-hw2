import argparse
import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlsplit

from src.base62 import decode
from src.shortener import URLShortener


class _ShortenerRequestHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/api/shorten":
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})
            return

        content_length = self.headers.get("Content-Length")
        try:
            length = int(content_length)
        except (TypeError, ValueError):
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid request"})
            return

        if length < 0:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid request"})
            return

        body = self.rfile.read(length)
        if len(body) != length:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid request"})
            return

        try:
            payload = json.loads(body)
        except ValueError:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid JSON"})
            return

        if not isinstance(payload, dict) or not isinstance(payload.get("url"), str):
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid URL"})
            return

        try:
            code = self.server.shortener.shorten(payload["url"])
        except ValueError:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid URL"})
            return

        self._send_json(
            HTTPStatus.CREATED,
            {
                "code": code,
                "short_url": f"http://localhost:8000/{code}",
            },
        )

    def do_GET(self):
        code = urlsplit(self.path).path.removeprefix("/")

        try:
            decode(code)
        except ValueError:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid code"})
            return

        try:
            url = self.server.shortener.expand(code)
        except ValueError:
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})
            return

        self.send_response(HTTPStatus.FOUND)
        self.send_header("Location", url)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class ShortenerHTTPServer(HTTPServer):
    def __init__(self, server_address, shortener):
        self.shortener = shortener
        super().__init__(server_address, _ShortenerRequestHandler)


def main():
    parser = argparse.ArgumentParser(description="Run the URL shortener server")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    with ShortenerHTTPServer(("127.0.0.1", args.port), URLShortener()) as server:
        server.serve_forever()


if __name__ == "__main__":
    main()
