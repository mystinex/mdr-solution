"""Structured JSON logging with context binding and secret redaction.

Operational telemetry only. Durable security/audit records belong in the
separate ``audit`` module/DB tables, never in log streams.
"""

from __future__ import annotations

import logging
import re
import sys
from collections.abc import MutableMapping
from typing import Any, TextIO

import structlog
from structlog.contextvars import bind_contextvars, clear_contextvars

_SENSITIVE_KEY = re.compile(
    r"(?i)(password|passwd|secret|token|authorization|api[_-]?key|"
    r"client[_-]?secret|cookie|private[_-]?key)"
)
REDACTED = "[REDACTED]"


def _redact_mapping(mapping: MutableMapping[str, Any]) -> MutableMapping[str, Any]:
    for key in list(mapping):
        value = mapping[key]
        if isinstance(key, str) and _SENSITIVE_KEY.search(key):
            mapping[key] = REDACTED
        else:
            mapping[key] = _redact_value(value)
    return mapping


def _redact_value(value: Any) -> Any:
    if isinstance(value, MutableMapping):
        return _redact_mapping(value)
    if isinstance(value, list):
        return [_redact_value(item) for item in value]
    if isinstance(value, tuple):
        return tuple(_redact_value(item) for item in value)
    return value


def redact_sensitive(
    _logger: Any,
    _method_name: str,
    event_dict: MutableMapping[str, Any],
) -> MutableMapping[str, Any]:
    """structlog processor: redact common secret-bearing keys recursively."""

    return _redact_mapping(event_dict)


def configure_logging(
    *,
    service: str,
    level: str = "INFO",
    stream: TextIO | None = None,
    json: bool = True,
) -> None:
    """Configure structlog JSON output with service + tenant/trace context."""

    level_value = getattr(logging, level.upper(), logging.INFO)
    target = stream if stream is not None else sys.stdout

    def add_service(
        _logger: Any,
        _method_name: str,
        event_dict: MutableMapping[str, Any],
    ) -> MutableMapping[str, Any]:
        event_dict.setdefault("service", service)
        return event_dict

    processors: list[Any] = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        add_service,
        redact_sensitive,
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
    ]
    if json:
        processors.append(structlog.processors.JSONRenderer())
    else:
        processors.append(structlog.dev.ConsoleRenderer())

    structlog.configure(
        processors=processors,
        wrapper_class=structlog.make_filtering_bound_logger(level_value),
        logger_factory=structlog.PrintLoggerFactory(file=target),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str | None = None) -> Any:
    return structlog.get_logger(name)


def bind_log_context(**values: Any) -> None:
    """Bind ``tenant_id``/``trace_id``/``event_id`` to subsequent log events."""

    bind_contextvars(**values)


def clear_log_context() -> None:
    clear_contextvars()


def reset_logging() -> None:
    structlog.reset_defaults()
