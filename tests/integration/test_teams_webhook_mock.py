"""F5 Teams webhook mock integration test (in-process, no external services)."""

from __future__ import annotations

import json
import threading
import urllib.request

import pytest
from tools.teams_webhook_mock import create_server

pytestmark = [pytest.mark.integration, pytest.mark.f5]


def test_teams_webhook_mock_accepts_and_exposes_messages() -> None:
    server = create_server(port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    port = int(server.server_address[1])
    base = f"http://127.0.0.1:{port}"

    try:
        with urllib.request.urlopen(f"{base}/health") as response:
            assert json.loads(response.read())["status"] == "ok"

        payload = {"text": "MDR test incident"}
        request = urllib.request.Request(
            f"{base}/teams",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(request) as response:
            assert json.loads(response.read())["status"] == "accepted"

        with urllib.request.urlopen(f"{base}/messages") as response:
            messages = json.loads(response.read())["messages"]
        assert messages == [payload]

        with urllib.request.urlopen(f"{base}/reset") as response:
            assert json.loads(response.read())["status"] == "reset"

        with urllib.request.urlopen(f"{base}/messages") as response:
            assert json.loads(response.read())["messages"] == []
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
