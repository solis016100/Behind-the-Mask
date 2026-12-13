from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from http.server import ThreadingHTTPServer

from btm.server import Handler, WEB


class ApiIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def get(self, path):
        with urlopen(self.base + path, timeout=3) as response:
            return response.status, json.load(response)

    def test_health(self):
        status, data = self.get("/api/health")
        self.assertEqual(200, status)
        self.assertEqual(68, data["nodes"])
        self.assertEqual(68, data["edges"])

    def test_browser_and_backend_share_same_json(self):
        status, data = self.get("/api/knowledge")
        self.assertEqual(200, status)
        self.assertEqual("source/AI-assignment.drawio", data["metadata"]["authoritative_source"])

    def test_ask_endpoint(self):
        request = Request(self.base + "/api/ask", data=json.dumps({"question": "What does blue symbolize?"}).encode(), headers={"Content-Type": "application/json"}, method="POST")
        with urlopen(request, timeout=3) as response:
            data = json.load(response)
        self.assertTrue(data["answer"].startswith("Blue facial makeup symbolizes cruelty and violence."))
        self.assertIn("personality and social identity", data["answer"])
        self.assertEqual({"diagram", "supplementary"}, {fact["layer"] for fact in data["provenance"]})

    def test_invalid_payload_is_400(self):
        request = Request(self.base + "/api/ask", data=b"not-json", method="POST")
        with self.assertRaises(HTTPError) as error:
            urlopen(request, timeout=3)
        self.assertEqual(400, error.exception.code)

    def test_ui_assets_serve(self):
        with urlopen(self.base + "/", timeout=3) as response:
            html = response.read().decode()
            self.assertEqual("no-store", response.headers.get("Cache-Control"))
        self.assertIn("Behind the Mask", html)
        self.assertIn('id="ask"', html)
        for removed in ("fully offline", "data-tab=", 'id="knowledge"', 'id="about"', "No external API"):
            self.assertNotIn(removed, html)
        for asset in ("app.js", "styles.css"):
            contents = (WEB / asset).read_bytes()
            digest = sha256(contents).hexdigest()[:16]
            url = f"{asset}?v={digest}"
            self.assertIn(f'"{url}"', html)
            with urlopen(self.base + "/" + url, timeout=3) as response:
                self.assertEqual(contents, response.read())
        self.assertNotIn(b"reply.confidence", (WEB / "app.js").read_bytes())

    def test_cli_emits_utf8_json(self):
        root = Path(__file__).resolve().parents[1]
        result = subprocess.run(
            [sys.executable, "-m", "btm.cli", "Does Traditional Instruments include Dizi?", "--json"],
            cwd=root, capture_output=True, encoding="utf-8", errors="strict", timeout=5,
        )
        self.assertEqual(0, result.returncode, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual("backward chaining", payload["method"])
        self.assertIn("Dizi", payload["answer"])


if __name__ == "__main__":
    unittest.main()

