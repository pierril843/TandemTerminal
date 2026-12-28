"""Opt-in, loopback-only viewer for the local TandemTerminal workflow catalog."""

from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import secrets
from urllib.parse import parse_qs

if __package__:
    from . import workflow_store as store
else:
    import workflow_store as store


SESSION_ID = re.compile(r"[0-9a-f]{32}")
CSP = (
    "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
    "font-src data:; img-src data:; connect-src 'self'; base-uri 'none'; "
    "form-action 'none'; frame-ancestors 'none'"
)


def create_server(root: Path, page: str, read_snapshot: Callable[[Path], dict]):
    """Return a bound server. Only its private URL and a few relative routes exist."""
    prefix = "/" + secrets.token_urlsafe(24) + "/"
    html = page.encode("utf-8")

    class Handler(BaseHTTPRequestHandler):
        timeout = 10

        def log_message(self, *args):
            # The URL contains a per-run capability. Don't log it or any request.
            pass

        def reply(self, status, data=None, *, viewer=False):
            body = html if viewer else b""
            if data is not None:
                body = json.dumps(data, allow_nan=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Cross-Origin-Resource-Policy", "same-origin")
            self.send_header("Content-Security-Policy", CSP)
            if status != 204:
                mime = "text/html" if viewer else "application/json"
                self.send_header("Content-Type", mime + "; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if body and self.command != "HEAD":
                self.wfile.write(body)

        def send_error(self, code, message=None, explain=None):
            # Keep local names, paths, and exception details out of error bodies.
            self.reply(code, {"error": self.responses[code][0]})

        def route(self):
            if self.headers.get_all("Host") != [host]:
                return self.send_error(403)
            origins = self.headers.get_all("Origin", [])
            if (origins or self.command == "POST") and origins != [origin]:
                return self.send_error(403)
            path, _, query = self.path.partition("?")
            if not path.startswith(prefix):
                return self.send_error(404)
            return path[len(prefix):], query

        def do_GET(self):
            route = self.route()
            if route is None:
                return
            path, query = route
            try:
                if not path:
                    return self.reply(200, viewer=True)
                if path == "catalog":
                    return self.reply(200, store.get_catalog(root))
                if path.startswith("session/"):
                    session_id = path.removeprefix("session/")
                    if SESSION_ID.fullmatch(session_id):
                        folder = store.get_folder(root, session_id)
                        data = read_snapshot(folder)
                        if data["done"]:
                            # A different launcher profile may have finalized this session.
                            store.update(root, folder, data)
                        if parse_qs(query, max_num_fields=8).get("key") == [data.get("key")]:
                            return self.reply(204)
                        return self.reply(200, data)
            except (FileNotFoundError, ValueError):
                # Missing, expired, or unreadable session.
                pass
            except OSError:
                return self.send_error(503)
            self.send_error(404)

        def do_POST(self):
            route = self.route()
            if route is None:
                return
            path, _ = route
            if path not in ("star", "retention"):
                return self.send_error(404)
            if self.headers.get_content_type() != "application/json":
                return self.send_error(415)
            lengths = self.headers.get_all("Content-Length", [])
            if ("Transfer-Encoding" in self.headers or len(lengths) != 1
                    or not re.fullmatch(r"[0-9]{1,4}", lengths[0]) or int(lengths[0]) > 1024):
                return self.send_error(400)
            try:
                length = int(lengths[0])
                body = self.rfile.read(length)
                if len(body) != length:
                    return self.send_error(400)
                payload = json.loads(body.decode("utf-8"))
                if not isinstance(payload, dict):
                    return self.send_error(400)
                if path == "star":
                    if (set(payload) != {"id", "starred"} or not isinstance(payload["id"], str)
                            or not SESSION_ID.fullmatch(payload["id"]) or type(payload["starred"]) is not bool):
                        return self.send_error(400)
                    store.set_star(root, payload["id"], payload["starred"])
                else:
                    if (set(payload) != {"days"} or type(payload["days"]) is not int
                            or payload["days"] not in (1, 7, 30)):
                        return self.send_error(400)
                    store.set_days(root, payload["days"])
                self.reply(200, store.get_catalog(root))
            except ValueError:
                self.send_error(400)
            except OSError:
                self.send_error(503)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    host = f"127.0.0.1:{server.server_port}"
    origin = "http://" + host
    server.url = origin + prefix
    return server


def serve(root: Path, page: str, read_snapshot: Callable[[Path], dict]):
    with create_server(root, page, read_snapshot) as server:
        print(server.url, flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
