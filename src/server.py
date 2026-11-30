import argparse
from html import escape
import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlsplit

from src.base62 import decode
from src.hash_table import LinearProbingHashTable
from src.shortener import URLShortener


_HOME_PAGE = """<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>URL shortener</title></head>
<body>
  <h1>URL shortener</h1>
  <form action="/" method="post">
    <label for="url">URL</label>
    <input id="url" name="url" type="url" required>
    <button type="submit">Shorten</button>
  </form>
  <p><a href="/table">View hash table</a></p>
</body>
</html>
"""


class _ShortenerRequestHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path == "/":
            self._handle_form_post()
            return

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
                "short_url": self._short_url(code),
            },
        )

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/":
            self._send_html(HTTPStatus.OK, _HOME_PAGE)
            return
        if path == "/table":
            self._send_html(HTTPStatus.OK, self._table_page())
            return

        code = path.removeprefix("/")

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

    def _handle_form_post(self):
        content_length = self.headers.get("Content-Length")
        try:
            length = int(content_length)
        except (TypeError, ValueError):
            self._send_html(HTTPStatus.BAD_REQUEST, "Invalid form submission")
            return

        if length < 0:
            self._send_html(HTTPStatus.BAD_REQUEST, "Invalid form submission")
            return

        body = self.rfile.read(length)
        if len(body) != length:
            self._send_html(HTTPStatus.BAD_REQUEST, "Invalid form submission")
            return

        try:
            form = parse_qs(body.decode("utf-8"), keep_blank_values=True)
        except (UnicodeDecodeError, ValueError):
            self._send_html(HTTPStatus.BAD_REQUEST, "Invalid form submission")
            return

        urls = form.get("url")
        if not urls or not urls[0]:
            self._send_html(HTTPStatus.BAD_REQUEST, "URL is required")
            return

        try:
            code = self.server.shortener.shorten(urls[0])
        except ValueError:
            self._send_html(HTTPStatus.BAD_REQUEST, "Invalid URL")
            return

        short_url = escape(self._short_url(code))
        page = f"""<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>Shortened URL</title></head>
<body>
  <h1>Shortened URL</h1>
  <p>Your short link:
    <a href="{short_url}">{short_url}</a>
  </p>
  <p><a href="/">Shorten another URL</a></p>
</body>
</html>
"""
        self._send_html(HTTPStatus.OK, page)

    def _short_url(self, code):
        forwarded_host = self._first_forwarded_value("X-Forwarded-Host")
        forwarded_proto = self._first_forwarded_value("X-Forwarded-Proto")

        host = forwarded_host or "localhost:8000"
        scheme = (forwarded_proto or "http").lower()
        if scheme not in ("http", "https"):
            scheme = "http"
        return f"{scheme}://{host}/{code}"

    def _first_forwarded_value(self, header_name):
        value = self.headers.get(header_name)
        if value is None:
            return None
        return value.split(",", 1)[0].strip() or None

    def _table_page(self):
        table = self.server.shortener._url_to_code
        if isinstance(table, LinearProbingHashTable):
            return self._linear_probing_table_page(table)

        capacity = table.capacity
        sections = []

        for bucket_index, first_node in enumerate(table._buckets):
            chain = []
            node = first_node
            while node is not None:
                url = node.key
                code = node.value
                trace = []
                hash_value = 0
                for character in url:
                    old_hash = hash_value
                    hash_value = (31 * hash_value + ord(character)) % capacity
                    character_literal = escape(repr(character))
                    trace.append(
                        "<li>h = (31 * "
                        f"{old_hash} + ord({character_literal})) % {capacity} "
                        f"= {hash_value}</li>"
                    )

                short_url = self._short_url(code)
                chain.append(
                    f"""<article class="node">
  <p>URL: <code>{escape(url)}</code></p>
  <p>Short code: <code>{escape(code)}</code></p>
  <p>Short link: <a href="{escape(short_url)}">{escape(short_url)}</a></p>
  <details>
    <summary>Horner hash calculation</summary>
    <p>Rule: h = (31 * h + ord(character)) % M</p>
    <ol>{"".join(trace)}</ol>
    <p>Final bucket: {hash_value}</p>
  </details>
</article>"""
                )
                node = node.next

            if not chain:
                chain_html = "<span class=\"empty\">Empty</span>"
            else:
                chain_html = '<span class="arrow"> → </span>'.join(chain)

            sections.append(
                f'<section class="bucket"><h2>Bucket {bucket_index}</h2>'
                f'<div class="chain">{chain_html}</div></section>'
            )

        return """<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>Hash table</title></head>
<body>
  <h1>Hash table buckets and chains</h1>
  <p>Bucket count: """ + str(capacity) + """</p>
  """ + "\n".join(sections) + """
  <p><a href="/">Back to URL shortener</a></p>
</body>
</html>
"""

    def _linear_probing_table_page(self, table):
        rows = []

        for index, slot in enumerate(table._slots):
            if slot is None:
                rows.append(
                    f'<tr><th scope="row">{index}</th>'
                    '<td class="empty">Empty</td><td></td><td></td><td></td><td></td></tr>'
                )
                continue

            if slot is table._TOMBSTONE:
                rows.append(
                    f'<tr><th scope="row">{index}</th>'
                    '<td class="tombstone">Deleted (tombstone)</td>'
                    '<td></td><td></td><td></td><td></td></tr>'
                )
                continue

            key, value = slot
            home_index = table._index_for(key)
            probe_path = []
            for offset in range(table.capacity):
                probe_index = (home_index + offset) % table.capacity
                probe_path.append(probe_index)
                probe_slot = table._slots[probe_index]
                if (
                    probe_slot is not None
                    and probe_slot is not table._TOMBSTONE
                    and probe_slot[0] == key
                ):
                    break

            rows.append(
                f"""<tr>
  <th scope="row">{index}</th>
  <td>Occupied</td>
  <td><code>{escape(key)}</code></td>
  <td><code>{escape(value)}</code></td>
  <td>{home_index}</td>
  <td>{escape(" → ".join(map(str, probe_path)))}</td>
</tr>"""
            )

        return """<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>Linear probing hash table</title></head>
<body>
  <h1>Linear probing hash table</h1>
  <p>Slot count: """ + str(table.capacity) + """</p>
  <p>Stored entries: """ + str(table.size) + """</p>
  <table>
    <thead><tr><th>Slot index</th><th>Status</th><th>Key (URL)</th>
      <th>Value (short code)</th><th>Home index</th><th>Probe path</th></tr></thead>
    <tbody>""" + "\n".join(rows) + """</tbody>
  </table>
  <p>Probe paths list the slots examined from the key's home index through its
  current slot. Empty slots and tombstones are shown distinctly.</p>
  <p><a href="/">Back to URL shortener</a></p>
</body>
</html>
"""

    def _send_html(self, status, content):
        body = content.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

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
    parser.add_argument(
        "--strategy",
        choices=("chaining", "linear_probing"),
        default="chaining",
        help="hash table implementation to use",
    )
    args = parser.parse_args()

    with ShortenerHTTPServer(
        ("127.0.0.1", args.port),
        URLShortener(strategy=args.strategy),
    ) as server:
        server.serve_forever()


if __name__ == "__main__":
    main()
