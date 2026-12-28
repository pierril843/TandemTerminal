"""Exercise the workflow viewer on a private loopback port and temporary catalog."""

from http.client import HTTPConnection
import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch
from urllib.parse import urlsplit

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
with patch.object(sys, "path", [str(SCRIPTS), *sys.path]):
    import workflow_view


class WorkflowViewTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name).resolve()
        self.folder = root / "private folder"
        self.folder.mkdir()
        self.snapshot = {
            "entries": [["12:00", "", "win", "mark", "Check build", "live"]],
            "done": False, "changed": 1234, "key": "current",
        }
        config = root / "config"
        self.session = workflow_view.store.register(config, self.folder, self.snapshot)
        self.reader = Mock(return_value=self.snapshot)
        server = workflow_view.create_server(config, "<title>Workflows</title>", self.reader)
        self.addCleanup(server.server_close)
        self.url = urlsplit(server.url)
        self.origin = f"http://{self.url.netloc}"
        worker = threading.Thread(target=server.serve_forever, args=(0.02,), daemon=True)
        worker.start()
        self.addCleanup(worker.join, 2)
        self.addCleanup(server.shutdown)

    def request(self, route, status=200, *, body=None, headers=None):
        path = route if route.startswith("/") else self.url.path + route
        client = HTTPConnection(self.url.hostname, self.url.port, timeout=4)
        try:
            client.request("GET" if body is None else "POST", path, body, headers or {})
            result = client.getresponse()
            content = result.read()
            self.assertEqual(result.status, status)
            self.assertEqual(result.getheader("Cache-Control"), "no-store")
            self.assertIsNone(result.getheader("Access-Control-Allow-Origin"))
            self.assertEqual(result.getheader("X-Frame-Options"), "DENY")
            if status == 204:
                self.assertEqual(content, b"")
            elif not route:
                self.assertIn("text/html", result.getheader("Content-Type"))
                self.assertIn("frame-ancestors 'none'", result.getheader("Content-Security-Policy"))
                return content.decode()
            else:
                self.assertIn("application/json", result.getheader("Content-Type"))
                self.assertNotIn(b"private folder", content)
                return json.loads(content)
        finally:
            client.close()

    def test_html_metadata_and_polling(self):
        self.assertEqual(self.url.hostname, "127.0.0.1")
        self.assertEqual(self.request(""), "<title>Workflows</title>")
        catalog = self.request("catalog")
        self.assertEqual(catalog["sessions"][0]["title"], "Check build")
        self.reader.assert_not_called()
        resource = "session/" + self.session
        self.assertEqual(self.request(resource), self.snapshot)
        self.reader.assert_called_once_with(self.folder)
        self.request(resource + "?key=current", 204)
        self.assertEqual(self.request(resource + "?key=older"), self.snapshot)
        self.reader.side_effect = FileNotFoundError(str(self.folder))
        self.request(resource, 404)

    def test_viewing_a_session_finalized_elsewhere_updates_the_catalog(self):
        self.snapshot["done"] = True
        self.assertFalse(self.request("catalog")["sessions"][0]["done"])
        self.assertTrue(self.request("session/" + self.session)["done"])
        self.assertTrue(self.request("catalog")["sessions"][0]["done"])

    def test_only_registered_ids_are_readable(self):
        for path in ("/", "/catalog", "session/../data", "session/" + "0" * 32,
                     "session/%2Ftmp", "session/" + self.session + "/data"):
            self.request(path, 404)
        self.request("catalog", 403, headers={"Host": "localhost"})
        self.request("catalog", 403, headers={"Origin": "https://example.org"})
        self.reader.assert_not_called()

    def test_only_same_origin_json_can_update_history(self):
        data = json.dumps({"days": 7})
        valid = {"Origin": self.origin, "Content-Type": "application/json"}
        self.request("retention", 403, body=data, headers={"Content-Type": "application/json"})
        self.request("retention", 403, body=data, headers={**valid, "Origin": "null"})
        self.request("retention", 415, body=data, headers={**valid, "Content-Type": "text/plain"})
        self.request("retention", 400, body=" " * 1025, headers=valid)
        self.request("retention", 400, body="{}", headers=valid)
        self.request("retention", 400, body='{"days":true}', headers=valid)
        self.request("retention", 400, body='{"days":2}', headers=valid)
        self.request("star", 400, body='{"id":"bad","starred":true}', headers=valid)
        self.assertEqual(self.request("catalog")["days"], 30)
        self.assertEqual(self.request("retention", body=data, headers=valid)["days"], 7)
        for starred in (True, False):
            payload = json.dumps({"id": self.session, "starred": starred})
            result = self.request("star", body=payload, headers=valid)
            self.assertEqual(result["sessions"][0]["starred"], starred)
        self.reader.assert_not_called()


if __name__ == "__main__":
    unittest.main()
