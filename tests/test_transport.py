import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from capstream.core import CapabilityError, Registry
from capstream.transport import RemoteRegistry, make_server


class TransportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        skill = self.root / "demo-skill"
        skill.mkdir()
        self.main = skill / "SKILL.md"
        self.main.write_text("---\nname: demo-skill\ndescription: Example.\n---\n# Example\n")
        self.registry = Registry(self.root / "store")
        self.pin = self.registry.publish(skill, "0.1.0")
        self.server = make_server(self.registry, 0)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.stop)
        self.origin = f"http://127.0.0.1:{self.server.server_port}"
        self.client = RemoteRegistry(self.origin)

    def stop(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()

    def test_remote_discovery_and_read(self):
        self.assertEqual(self.client.discover()[0]["digest"], self.pin)
        self.assertEqual(self.client.read(self.pin, "SKILL.md"), self.main.read_bytes())

    def test_remote_wrong_pin(self):
        with self.assertRaises(CapabilityError):
            self.client.read("sha256:" + "0" * 64, "SKILL.md")

    def test_remote_traversal(self):
        with self.assertRaises(CapabilityError):
            self.client.read(self.pin, "../SKILL.md")

    def test_remote_rejects_cleartext_outside_loopback(self):
        with self.assertRaises(CapabilityError):
            RemoteRegistry("http://example.org")

    def test_remote_rejects_credentials_and_paths(self):
        for origin in ["https://user:pass@example.org", "https://example.org/foo", "https://example.org?x=y"]:
            with self.subTest(origin=origin), self.assertRaises(CapabilityError):
                RemoteRegistry(origin)

    def test_host_header(self):
        req = urllib.request.Request(self.origin + "/v1/capabilities", headers={"Host":"example.org"})
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(req)
        self.assertEqual(ctx.exception.code, 404)

    def test_server_read_only(self):
        req = urllib.request.Request(self.origin + "/v1/capabilities", data=b"{}", method="POST")
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(req)
        self.assertEqual(ctx.exception.code, 501)

    def test_remote_redirect_rejected(self):
        from http.server import BaseHTTPRequestHandler, HTTPServer
        class Redirect(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(302)
                self.send_header('Location', self.server.target)
                self.end_headers()
            def log_message(self, *args):
                pass
        with HTTPServer(('127.0.0.1', 0), Redirect) as server:
            server.target = self.origin + '/v1/capabilities'
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                with self.assertRaises(CapabilityError):
                    RemoteRegistry(f'http://127.0.0.1:{server.server_port}').discover()
            finally:
                server.shutdown()
                thread.join()
