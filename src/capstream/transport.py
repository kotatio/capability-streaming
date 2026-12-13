"""Experimental read-only HTTP transport; loopback server, explicit pinned reads."""
from __future__ import annotations

import http.server
import urllib.error
import urllib.parse
import urllib.request

from .core import (CapabilityError, Registry, MAX_MANIFEST, canonical_json, hex_digest,
                   parse_json, require, validate_path, verify_manifest, verify_file)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class RemoteRegistry:
    def __init__(self, origin: str, timeout: float = 10):
        u = urllib.parse.urlsplit(origin)
        require(u.scheme in {"http", "https"} and bool(u.hostname) and not u.username and not u.password and not u.query and not u.fragment and u.path in {"", "/"}, "expected an HTTP(S) origin without path or credentials")
        require(u.scheme == "https" or u.hostname in {"localhost", "127.0.0.1", "::1"}, "cleartext HTTP is loopback-only")
        self.origin = origin.rstrip("/")
        self.timeout = timeout
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect())

    def _get(self, path: str, limit: int) -> bytes:
        try:
            with self.opener.open(self.origin + path, timeout=self.timeout) as response:
                require(response.status == 200, "unexpected server status")
                raw = response.read(limit + 1)
        except (OSError, urllib.error.URLError) as exc:
            raise CapabilityError(f"registry request failed: {exc}") from exc
        require(len(raw) <= limit, "response exceeds size limit")
        return raw

    def discover(self):
        entries = parse_json(self._get("/v1/capabilities", MAX_MANIFEST))
        require(isinstance(entries, list), "invalid discovery response")
        return entries  # untrusted hints; a pin must be selected independently by the operator

    def manifest(self, pin: str) -> dict:
        m = parse_json(self._get("/v1/manifests/" + hex_digest(pin), MAX_MANIFEST))
        verify_manifest(m, pin)
        return m

    def read(self, pin: str, path: str) -> bytes:
        validate_path(path)
        m = self.manifest(pin)
        rec = next((f for f in m["files"] if f["path"] == path), None)
        require(rec is not None, "file not in approved manifest")
        raw = self._get("/v1/files/" + hex_digest(pin) + "/" + urllib.parse.quote(path, safe="/"), rec["size"])
        return verify_file(m, path, raw, pin)


def make_server(registry: Registry, port: int = 8765):
    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            pass  # no content or access log by default

        def do_GET(self):
            try:
                require(self.headers.get("Host") in {f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}"}, "invalid host")
                path = urllib.parse.urlsplit(self.path)
                require(not path.query and not path.fragment, "unsupported request")
                parts = path.path.split("/")
                if parts == ["", "v1", "capabilities"]:
                    raw = canonical_json(registry.discover())
                    mime = "application/json"
                elif len(parts) == 4 and parts[1:3] == ["v1", "manifests"]:
                    raw = canonical_json(registry.manifest("sha256:" + parts[3]))
                    mime = "application/json"
                elif len(parts) >= 5 and parts[1:3] == ["v1", "files"]:
                    raw = registry.read("sha256:" + parts[3], "/".join(parts[4:]))
                    mime = "application/octet-stream"
                else:
                    raise CapabilityError("unknown endpoint")
            except (CapabilityError, OSError):
                self.send_error(404, "Resource unavailable")
                return
            self.send_response(200)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(raw)

    return http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler)
