"""Teams webhook mock for local/dev notification tests.

Run standalone:
    python tools/teams_webhook_mock.py --port 8080
"""

from __future__ import annotations

import argparse
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any


class TeamsMockState:
    def __init__(self) -> None:
        self._messages: list[Any] = []
        self._lock = threading.Lock()

    def add(self, payload: Any) -> None:
        with self._lock:
            self._messages.append(payload)

    def snapshot(self) -> list[Any]:
        with self._lock:
            return list(self._messages)

    def reset(self) -> None:
        with self._lock:
            self._messages.clear()


class TeamsWebhookHandler(BaseHTTPRequestHandler):
    server_version = "MDRTeamsMock/0.1"

    def _send_json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _state(self) -> TeamsMockState:
        return self.server.state

    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]
        if path == "/health":
            self._send_json(200, {"status": "ok"})
        elif path == "/messages":
            self._send_json(200, {"messages": self._state().snapshot()})
        elif path == "/reset":
            self._state().reset()
            self._send_json(200, {"status": "reset"})
        else:
            self._send_json(404, {"error": "not found"})

    def do_POST(self) -> None:
        path = self.path.split("?", 1)[0]
        if path not in {"/teams", "/"}:
            self._send_json(404, {"error": "not found"})
            return

        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length) if length else b""
        try:
            payload: Any = json.loads(body) if body else None
        except json.JSONDecodeError:
            payload = {"raw": body.decode("utf-8", "replace")}

        self._state().add(payload)
        self._send_json(200, {"status": "accepted"})

    def log_message(self, format_: str, *args: Any) -> None:
        return


def create_server(
    host: str = "127.0.0.1",
    port: int = 8080,
    state: TeamsMockState | None = None,
) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer((host, port), TeamsWebhookHandler)
    server.state = state or TeamsMockState()
    return server


def main() -> int:
    parser = argparse.ArgumentParser(description="MDR Teams webhook mock")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()

    server = create_server(args.host, args.port)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
