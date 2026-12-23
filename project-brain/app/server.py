"""Local read-only web server for the project brain.

Run ``python app/server.py`` and open http://127.0.0.1:8765/ . Standard
library only. The server binds to 127.0.0.1, serves the static client and a
small JSON API over the Markdown files, and never writes to the brain.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable
from urllib.parse import parse_qs, unquote, urlsplit

APP_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(APP_DIR))

from brain import Brain, BrainPathError  # noqa: E402

HOST = "127.0.0.1"
DEFAULT_PORT = 8765
STATIC_DIR = APP_DIR / "static"
CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".svg": "image/svg+xml",
    ".ico": "image/x-icon",
}
ALLOWED_HOSTS = {"127.0.0.1", "localhost", "[::1]"}
SECURITY_HEADERS = {
    "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Content-Security-Policy": "default-src 'self'; img-src 'self' data:; object-src 'none'; "
                               "base-uri 'none'; frame-ancestors 'none'",
}


def api_routes(brain: Brain) -> dict[str, Callable[[dict[str, str]], Any]]:
    """Map each API path to a function of the query parameters."""
    return {
        "/api/version": lambda q: brain.api_version(),
        "/api/config": lambda q: brain.api_config(),
        "/api/refs": lambda q: brain.api_refs(),
        "/api/overview": lambda q: brain.api_overview(),
        "/api/roadmap": lambda q: brain.api_roadmap(),
        "/api/calendar": lambda q: brain.api_calendar(),
        "/api/questions": lambda q: brain.api_questions(),
        "/api/dependencies": lambda q: brain.api_dependencies(),
        "/api/assessment": lambda q: brain.api_assessment(),
        "/api/assessment/report": lambda q: brain.api_assessment_report(),
        "/api/decisions": lambda q: brain.api_decisions(),
        "/api/log": lambda q: brain.api_log(),
        "/api/library": lambda q: brain.api_library(),
        "/api/file": lambda q: brain.api_file(q.get("path", "")),
        "/api/search": lambda q: brain.api_search(q.get("q", "")),
    }


def static_file(name: str) -> Path:
    """Resolve a static asset by flat file name; raise if it is not one."""
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", name) or ".." in name:
        raise BrainPathError("not a static file name")
    path = (STATIC_DIR / name).resolve()
    if path.parent != STATIC_DIR.resolve() or path.suffix not in CONTENT_TYPES or not path.is_file():
        raise FileNotFoundError(name)
    return path


def make_handler(brain: Brain, verbose: bool = False) -> type[BaseHTTPRequestHandler]:
    """Build the request handler class bound to one brain."""
    routes = api_routes(brain)

    class Handler(BaseHTTPRequestHandler):
        server_version = "BrainCompanion/1"
        protocol_version = "HTTP/1.1"

        def log_message(self, fmt: str, *args: Any) -> None:  # noqa: D401
            if verbose:
                super().log_message(fmt, *args)

        def _send(self, status: int, body: bytes, content_type: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            for key, value in SECURITY_HEADERS.items():
                self.send_header(key, value)
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        def _json(self, status: int, payload: Any) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self._send(status, body, "application/json; charset=utf-8")

        def _host_ok(self) -> bool:
            host = (self.headers.get("Host") or "").strip().lower()
            return re.sub(r":\d+$", "", host) in ALLOWED_HOSTS

        def do_GET(self) -> None:  # noqa: N802
            try:
                self._route()
            except (BrokenPipeError, ConnectionError):
                pass

        do_HEAD = do_GET  # noqa: N815

        def _method_not_allowed(self) -> None:
            self._json(405, {"error": "read-only: only GET and HEAD are supported"})

        do_POST = do_PUT = do_DELETE = do_PATCH = _method_not_allowed  # noqa: N815

        def _route(self) -> None:
            if not self._host_ok():
                self._json(403, {"error": "forbidden host"})
                return
            url = urlsplit(self.path)
            path = unquote(url.path)
            query = {key: values[-1] for key, values in parse_qs(url.query, keep_blank_values=True).items()}
            if path in routes:
                try:
                    self._json(200, routes[path](query))
                except BrainPathError as exc:
                    self._json(400, {"error": str(exc)})
                except FileNotFoundError as exc:
                    self._json(404, {"error": f"not found: {exc}"})
                except Exception as exc:  # a half-written file must not kill the server
                    self._json(500, {"error": f"{type(exc).__name__}: {exc}"})
                return
            if path.startswith("/api/"):
                self._json(404, {"error": "unknown endpoint"})
                return
            name = "index.html" if path in ("/", "/index.html") else path[len("/static/"):] \
                if path.startswith("/static/") else ""
            try:
                target = static_file(name)
            except (BrainPathError, FileNotFoundError):
                self._json(404, {"error": "not found"})
                return
            self._send(200, target.read_bytes(), CONTENT_TYPES[target.suffix])

    return Handler


def make_server(brain_dir: Path, port: int = DEFAULT_PORT, verbose: bool = False) -> ThreadingHTTPServer:
    """Create (but do not start) the HTTP server on 127.0.0.1."""
    server = ThreadingHTTPServer((HOST, port), make_handler(Brain(brain_dir), verbose))
    server.daemon_threads = True
    return server


def main(argv: list[str] | None = None) -> int:
    """Command-line entry point."""
    parser = argparse.ArgumentParser(description="Read-only companion app for the project brain.")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help=f"port on 127.0.0.1 (default {DEFAULT_PORT})")
    parser.add_argument("--brain", type=Path, default=APP_DIR.parent / "brain",
                        help="path to the brain folder (default ../brain next to the app)")
    parser.add_argument("--open", action="store_true", help="open the browser once the server is up")
    parser.add_argument("--verbose", action="store_true", help="log every request")
    args = parser.parse_args(argv)

    brain_dir = args.brain.resolve()
    if not brain_dir.is_dir():
        print(f"Brain folder not found: {brain_dir}", file=sys.stderr)
        return 2
    try:
        server = make_server(brain_dir, args.port, args.verbose)
    except OSError as exc:
        print(f"Cannot listen on {HOST}:{args.port} ({exc}). Is it already running? Try --port.", file=sys.stderr)
        return 1
    url = f"http://{HOST}:{server.server_address[1]}/"
    print(f"Brain:  {brain_dir}\nServing {url}  (read-only, Ctrl+C to stop)", flush=True)
    if args.open:
        threading.Timer(0.4, webbrowser.open, args=(url,)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
