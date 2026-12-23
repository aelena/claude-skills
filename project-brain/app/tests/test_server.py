"""End-to-end tests of the HTTP server against the fixture brain."""

from __future__ import annotations

import http.client
import json
import sys
import threading
import unittest
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import server  # noqa: E402

BRAIN = Path(__file__).resolve().parent / "fixtures" / "brain"


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.httpd = server.make_server(BRAIN, port=0)
        cls.port = cls.httpd.server_address[1]
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls.thread.join(timeout=5)

    def request(self, path: str, method: str = "GET", host: str | None = None) -> tuple[int, dict, bytes]:
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        try:
            conn.putrequest(method, path, skip_host=True)
            conn.putheader("Host", host or f"127.0.0.1:{self.port}")
            conn.endheaders()
            res = conn.getresponse()
            return res.status, dict(res.getheaders()), res.read()
        finally:
            conn.close()

    def get_json(self, path: str) -> dict:
        status, headers, body = self.request(path)
        self.assertEqual(status, 200, body[:200])
        self.assertTrue(headers["Content-Type"].startswith("application/json"))
        return json.loads(body)

    def test_binds_to_loopback_only(self) -> None:
        self.assertEqual(self.httpd.server_address[0], "127.0.0.1")

    def test_shell_and_static_assets(self) -> None:
        status, headers, body = self.request("/")
        self.assertEqual(status, 200)
        self.assertIn(b"<title>Project brain</title>", body)
        self.assertIn("default-src 'self'", headers["Content-Security-Policy"])
        self.assertEqual(headers["Cache-Control"], "no-store")
        for name, kind in (("app.js", "text/javascript"), ("app.css", "text/css")):
            status, headers, body = self.request("/static/" + name)
            self.assertEqual(status, 200)
            self.assertTrue(headers["Content-Type"].startswith(kind))
            self.assertGreater(len(body), 1000)

    def test_every_endpoint_answers(self) -> None:
        for path in ("/api/version", "/api/config", "/api/refs", "/api/overview", "/api/roadmap", "/api/calendar",
                     "/api/questions",
                     "/api/dependencies", "/api/assessment", "/api/assessment/report", "/api/decisions",
                     "/api/log", "/api/library", "/api/search?q=account"):
            with self.subTest(path=path):
                self.assertIsInstance(self.get_json(path), dict)

    def test_every_library_file_renders(self) -> None:
        groups = self.get_json("/api/library")["groups"]
        paths = [f["path"] for g in groups for f in g["files"]]
        self.assertEqual(len(paths), 12)
        for path in paths:
            with self.subTest(path=path):
                data = self.get_json("/api/file?path=" + quote(path))
                self.assertEqual(data["path"], path)
                self.assertTrue(data["html"])

    def test_path_traversal_is_rejected(self) -> None:
        attempts = ["../outside.md", "..%2Foutside.md", "%2e%2e/outside.md", "codebase/../../outside.md",
                    "..%5Coutside.md", "C:%5CWindows%5Cwin.ini", "/etc/passwd", "%2Fetc%2Fhosts.md",
                    "questions.md%00.txt", "", "..%2F..%2Fserver.py", "....//outside.md"]
        for attempt in attempts:
            with self.subTest(path=attempt):
                status, _, body = self.request("/api/file?path=" + attempt)
                self.assertIn(status, (400, 404))
                self.assertNotIn(b"must never serve it", body)
        for path in ("/static/../server.py", "/static/..%2Fserver.py", "/static/%2e%2e/brain.py", "/server.py",
                     "/static/", "/static/tests/test_server.py", "/..%2f..%2ftests/fixtures/outside.md"):
            with self.subTest(path=path):
                status, _, body = self.request(path)
                self.assertEqual(status, 404)
                self.assertNotIn(b"import", body)

    def test_missing_file_and_unknown_endpoint(self) -> None:
        self.assertEqual(self.request("/api/file?path=nope.md")[0], 404)
        self.assertEqual(self.request("/api/nope")[0], 404)

    def test_read_only_methods(self) -> None:
        for method in ("POST", "PUT", "DELETE", "PATCH"):
            with self.subTest(method=method):
                self.assertEqual(self.request("/api/questions", method=method)[0], 405)
        status, headers, body = self.request("/api/version", method="HEAD")
        self.assertEqual((status, body), (200, b""))
        self.assertGreater(int(headers["Content-Length"]), 0)

    def test_foreign_host_header_is_refused(self) -> None:
        self.assertEqual(self.request("/api/version", host="evil.example")[0], 403)
        self.assertEqual(self.request("/api/version", host=f"localhost:{self.port}")[0], 200)

    def test_version_changes_when_a_file_changes(self) -> None:
        import os
        target = BRAIN / "sources" / "kickoff.txt"
        before = self.get_json("/api/version")["version"]
        stat = target.stat()
        try:
            os.utime(target, (stat.st_atime, stat.st_mtime + 5))
            self.assertNotEqual(self.get_json("/api/version")["version"], before)
        finally:
            os.utime(target, (stat.st_atime, stat.st_mtime))
        self.assertEqual(self.get_json("/api/version")["version"], before)


if __name__ == "__main__":
    unittest.main()
