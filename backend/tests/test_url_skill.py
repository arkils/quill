import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

from app.skills.url import BLOCKED_ERROR, _ensure_http_url, _normalize, scan_website


CHALLENGE_HTML = """<!doctype html>
<html>
  <head><title>Just a moment...</title></head>
  <body>Performing security verification. Verify you are not a bot.</body>
</html>
"""

PUBLIC_HTML = """<!doctype html>
<html>
  <head><title>Example courses</title></head>
  <body>
    <h1>Course list</h1>
    <p>Artificial intelligence and data science are offered this year.</p>
  </body>
</html>
"""


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/blocked"):
            body = CHALLENGE_HTML.encode("utf-8")
            self.send_response(403)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("cf-mitigated", "challenge")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        body = PUBLIC_HTML.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        return


class UrlSkillTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def test_public_page_is_stored(self):
        with tempfile.TemporaryDirectory() as folder:
            result = scan_website(
                {"id": "public-site", "url": f"{self.base}/courses", "name": "courses"},
                Path(folder),
            )
        self.assertEqual(result["status"], "ok")
        self.assertIsNone(result["error"])
        self.assertEqual(len(result["pages"]), 1)
        self.assertIn("Artificial intelligence", result["text"])

    def test_protection_page_reports_blocked_reading(self):
        with tempfile.TemporaryDirectory() as folder:
            result = scan_website(
                {"id": "blocked-site", "url": f"{self.base}/blocked", "name": "blocked"},
                Path(folder),
            )
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["error"], BLOCKED_ERROR)
        self.assertEqual(result["pages"], [])
        self.assertEqual(result["text"], "")
        self.assertNotEqual(result["error"], "Failed to read")

    def test_bare_domain_is_treated_as_https(self):
        self.assertEqual(_ensure_http_url("example.ac.uk"), "https://example.ac.uk")
        self.assertEqual(_normalize("example.ac.uk"), "https://example.ac.uk/")

        fetched = []

        def fake_fetch(_client, url):
            fetched.append(url)
            return url, PUBLIC_HTML

        with tempfile.TemporaryDirectory() as folder:
            with patch("app.skills.url._fetch_page", fake_fetch):
                result = scan_website(
                    {"id": "bare-site", "url": "example.ac.uk", "name": "example.ac.uk"},
                    Path(folder),
                )
        self.assertEqual(fetched[0], "https://example.ac.uk/")
        self.assertEqual(result["status"], "ok")
        self.assertIn("Artificial intelligence", result["text"])


if __name__ == "__main__":
    unittest.main()
