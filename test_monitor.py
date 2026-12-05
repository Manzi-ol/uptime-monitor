import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

from monitor import check_target, transitions


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        code = 200 if self.path == "/ok" else 404
        self.send_response(code)
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, *_args):
        pass


class MonitorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def test_successful_check(self):
        result = check_target({"name": "ok", "url": self.base + "/ok"})
        self.assertTrue(result["ok"])
        self.assertEqual(result["status"], 200)
        self.assertIsNone(result["error"])

    def test_unexpected_status_fails(self):
        result = check_target({"name": "missing", "url": self.base + "/missing"})
        self.assertFalse(result["ok"])
        self.assertEqual(result["status"], 404)

    def test_connection_error_is_captured(self):
        result = check_target({"name": "dead", "url": "http://127.0.0.1:1"}, timeout=1)
        self.assertFalse(result["ok"])
        self.assertIsNone(result["status"])
        self.assertTrue(result["error"])

    def test_transitions_only_reports_changes(self):
        previous = {"https://a.test": True, "https://b.test": True}
        results = [
            {"url": "https://a.test", "ok": True},
            {"url": "https://b.test", "ok": False},
            {"url": "https://c.test", "ok": True},
        ]
        changed = transitions(previous, results)
        self.assertEqual([item["url"] for item in changed], ["https://b.test"])


if __name__ == "__main__":
    unittest.main()