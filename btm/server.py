"""Small EDEN-safe HTTP server: no packages, database, or external calls."""
from __future__ import annotations

import argparse
from hashlib import sha256
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
import json
from urllib.parse import urlparse

from .engine import Engine, ROOT


WEB = ROOT / "web"


def versioned_index() -> bytes:
    html = (WEB / "index.html").read_text(encoding="utf-8")
    for asset in ("app.js", "styles.css"):
        digest = sha256((WEB / asset).read_bytes()).hexdigest()[:16]
        html = html.replace(f'"{asset}"', f'"{asset}?v={digest}"')
    return html.encode("utf-8")


class Handler(SimpleHTTPRequestHandler):
    engine = Engine()
    index = versioned_index()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(WEB), **kwargs)

    def send_head(self):
        if urlparse(self.path).path not in ("/", "/index.html"):
            return super().send_head()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(self.index)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        return BytesIO(self.index)

    def _json(self, payload, status=HTTPStatus.OK):
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/health":
            return self._json({"status": "ok", "version": "0.2.0", "nodes": len(self.engine.nodes), "edges": len(self.engine.edges)})
        if path == "/api/knowledge":
            return self._json(self.engine.kb)
        return super().do_GET()

    def do_POST(self):
        if urlparse(self.path).path != "/api/ask":
            return self._json({"error": "not found"}, HTTPStatus.NOT_FOUND)
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length > 32_768:
                raise ValueError("request too large")
            body = json.loads(self.rfile.read(length) or b"{}")
            question = body.get("question", "")
            if not isinstance(question, str):
                raise ValueError("question must be a string")
            return self._json(self.engine.ask(question[:2000]))
        except (ValueError, json.JSONDecodeError) as exc:
            return self._json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)

    def log_message(self, fmt, *args):
        print(f"[http] {self.address_string()} {fmt % args}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Behind the Mask local API and UI")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Behind the Mask: http://{args.host}:{server.server_port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()

