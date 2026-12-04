"""Unit tests for structured JSON logging and secret redaction."""

from __future__ import annotations

import io
import json
from typing import Any

from mdr_foundation.observability.logging import (
    REDACTED,
    bind_log_context,
    clear_log_context,
    configure_logging,
    get_logger,
    redact_sensitive,
    reset_logging,
)


def test_redact_sensitive_processor_redacts_nested_keys() -> None:
    event: dict[str, Any] = {
        "event": "test",
        "password": "p",
        "nested": {"token": "t", "ok": "visible"},
        "items": [{"api_key": "k"}],
    }
    result = redact_sensitive(None, "info", event)
    assert result["password"] == REDACTED
    assert result["nested"]["token"] == REDACTED
    assert result["nested"]["ok"] == "visible"
    assert result["items"][0]["api_key"] == REDACTED


def test_configure_logging_emits_json_with_context_and_redaction() -> None:
    stream = io.StringIO()
    configure_logging(service="svc-test", level="INFO", stream=stream)
    try:
        bind_log_context(tenant_id="tenant-a", trace_id="trace-1", event_id="event-1")
        get_logger("svc-test").info(
            "request.processed",
            password="super-secret",
            nested={"authorization": "Bearer abc"},
        )
    finally:
        clear_log_context()
        reset_logging()

    payload = json.loads(stream.getvalue().strip())
    assert payload["event"] == "request.processed"
    assert payload["service"] == "svc-test"
    assert payload["level"] == "info"
    assert payload["tenant_id"] == "tenant-a"
    assert payload["trace_id"] == "trace-1"
    assert payload["event_id"] == "event-1"
    assert payload["password"] == REDACTED
    assert payload["nested"]["authorization"] == REDACTED
    assert "super-secret" not in stream.getvalue()
    assert "Bearer abc" not in stream.getvalue()
