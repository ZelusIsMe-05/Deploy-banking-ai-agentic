"""Local development helper for the static chat frontend.

Docker serves ``chat.html`` with Nginx. This script exists only for running
the same frontend directly from Python while developing locally.
"""
from __future__ import annotations

from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


HOST = "127.0.0.1"
PORT = 8501
FRONTEND_DIR = Path(__file__).resolve().parent


class ChatHandler(SimpleHTTPRequestHandler):
    """Serve frontend files and map ``/`` to ``chat.html``."""

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, directory=str(FRONTEND_DIR), **kwargs)

    def do_GET(self) -> None:  # noqa: N802
        if self.path in {"", "/"}:
            self.path = "/chat.html"
        super().do_GET()


def main() -> None:
    server = ThreadingHTTPServer((HOST, PORT), ChatHandler)
    print(f"Serving frontend at http://{HOST}:{PORT}")
    print("Make sure the backend is running at http://localhost:8000")
    server.serve_forever()


if __name__ == "__main__":
    main()
