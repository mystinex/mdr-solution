"""Canonical broker-agnostic envelope models.

Shapes mirror the approved Gate 3 contracts:

- ``contracts/messaging/messaging-envelope.schema.json`` (1.0.0)
- ``contracts/pipeline/dlq-envelope.schema.json`` (0.1.0)

These dataclasses are transport wrappers only. They never contain detection,
scoring, or incident logic, and the payload is treated as an opaque object.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any, cast
from uuid import uuid4

ENVELOPE_VERSION = "1.0.0"
DLQ_VERSION = "0.1.0"


class StreamName(StrEnum):
    """Canonical logical streams (``common/definitions.schema.json#/$defs/streamName``)."""

    SILVER_INGEST = "mdr.silver.ingest"
    GOLD_DETECT = "mdr.gold.detect"
    PATTERN_SIGNALS = "mdr.pattern.signals"
    GOLD_CORRELATE = "mdr.gold.correlate"
    FINDINGS_RISK = "mdr.findings.risk"
    INCIDENTS_BUILD = "mdr.incidents.build"
    NOTIFICATIONS_DISPATCH = "mdr.notifications.dispatch"
    DLQ = "mdr.dlq"


class SourceStage(StrEnum):
    """Pipeline stage that produced a failed item."""

    NORMALIZATION = "normalization"
    DETECTION = "detection"
    CORRELATION = "correlation"
    RISK_SCORING = "risk_scoring"
    INCIDENT_BUILDING = "incident_building"
    NOTIFICATION = "notification"


class FailureCategory(StrEnum):
    """Normalized failure class for quarantine and DLQ routing."""

    SCHEMA_VALIDATION = "schema_validation"
    UNMAPPED_MISSING_REASON = "unmapped_missing_reason"
    MAPPING_ERROR = "mapping_error"
    DETECTION_ERROR = "detection_error"
    CORRELATION_ERROR = "correlation_error"
    RISK_SCORING_ERROR = "risk_scoring_error"
    INCIDENT_ERROR = "incident_error"
    NOTIFICATION_ERROR = "notification_error"
    CONFIGURATION_INVALID = "configuration_invalid"
    DOWNSTREAM_UNAVAILABLE = "downstream_unavailable"
    UNKNOWN = "unknown"


def utc_now_iso() -> str:
    """Return an ISO-8601 UTC timestamp with millisecond precision and ``Z``."""

    return datetime.now(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


@dataclass(frozen=True, slots=True)
class MessageEnvelope:
    """Broker-agnostic transport envelope for any canonical payload."""

    stream: StreamName
    tenant_id: str
    trace_id: str
    idempotency_key: str
    producer: str
    schema_ref: str
    payload: dict[str, Any]
    message_id: str = field(default_factory=lambda: str(uuid4()))
    published_at: str = field(default_factory=utc_now_iso)
    envelope_version: str = ENVELOPE_VERSION
    schema_version: str | None = None
    content_type: str = "application/json"
    content_encoding: str = "utf-8"
    partition_key: str | None = None
    correlation_id: str | None = None
    causation_id: str | None = None
    reply_to: str | None = None
    headers: dict[str, str] = field(default_factory=dict)
    attempt: int = 1
    redelivered: bool = False
    original_stream: StreamName | None = None
    dlq_ref: str | None = None

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "envelope_version": self.envelope_version,
            "message_id": self.message_id,
            "stream": self.stream.value,
            "tenant_id": self.tenant_id,
            "trace_id": self.trace_id,
            "idempotency_key": self.idempotency_key,
            "published_at": self.published_at,
            "producer": self.producer,
            "schema_ref": self.schema_ref,
            "content_type": self.content_type,
            "content_encoding": self.content_encoding,
            "attempt": self.attempt,
            "redelivered": self.redelivered,
            "payload": self.payload,
        }
        if self.schema_version is not None:
            data["schema_version"] = self.schema_version
        if self.partition_key is not None:
            data["partition_key"] = self.partition_key
        if self.correlation_id is not None:
            data["correlation_id"] = self.correlation_id
        if self.causation_id is not None:
            data["causation_id"] = self.causation_id
        if self.reply_to is not None:
            data["reply_to"] = self.reply_to
        if self.headers:
            data["headers"] = dict(self.headers)
        if self.original_stream is not None:
            data["original_stream"] = self.original_stream.value
        if self.dlq_ref is not None:
            data["dlq_ref"] = self.dlq_ref
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> MessageEnvelope:
        original_stream = data.get("original_stream")
        schema_version = data.get("schema_version")
        return cls(
            stream=StreamName(str(data["stream"])),
            tenant_id=str(data["tenant_id"]),
            trace_id=str(data["trace_id"]),
            idempotency_key=str(data["idempotency_key"]),
            producer=str(data["producer"]),
            schema_ref=str(data["schema_ref"]),
            payload=cast(dict[str, Any], data["payload"]),
            message_id=str(data["message_id"]),
            published_at=str(data["published_at"]),
            envelope_version=str(data.get("envelope_version", ENVELOPE_VERSION)),
            schema_version=str(schema_version) if schema_version is not None else None,
            content_type=str(data.get("content_type", "application/json")),
            content_encoding=str(data.get("content_encoding", "utf-8")),
            partition_key=cast(str | None, data.get("partition_key")),
            correlation_id=cast(str | None, data.get("correlation_id")),
            causation_id=cast(str | None, data.get("causation_id")),
            reply_to=cast(str | None, data.get("reply_to")),
            headers=cast(dict[str, str], data.get("headers") or {}),
            attempt=int(data.get("attempt", 1)),
            redelivered=bool(data.get("redelivered", False)),
            original_stream=StreamName(str(original_stream)) if original_stream else None,
            dlq_ref=cast(str | None, data.get("dlq_ref")),
        )

    def to_wire(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, separators=(",", ":"))

    @classmethod
    def from_wire(cls, wire: str | bytes) -> MessageEnvelope:
        return cls.from_dict(json.loads(wire))

    def next_attempt(self) -> MessageEnvelope:
        """Return a redelivery envelope with a new message id and attempt."""

        return replace(
            self,
            message_id=str(uuid4()),
            published_at=utc_now_iso(),
            attempt=self.attempt + 1,
            redelivered=True,
        )


@dataclass(frozen=True, slots=True)
class ReceivedMessage:
    """A consumed envelope plus the adapter delivery coordinates."""

    envelope: MessageEnvelope
    broker_message_id: str
    consumer_group: str
    consumer: str


@dataclass(frozen=True, slots=True)
class DlqEnvelope:
    """Dead-letter envelope for an item that exhausted retries."""

    source_stage: SourceStage
    source_stream: StreamName
    consumer_group: str
    failure_category: FailureCategory
    error_code: str
    error_message: str
    attempt: int
    tenant_id: str
    trace_id: str
    idempotency_key: str
    original_envelope: dict[str, Any]
    dlq_id: str = field(default_factory=lambda: str(uuid4()))
    failed_at: str = field(default_factory=utc_now_iso)
    dlq_version: str = DLQ_VERSION
    original_envelope_ref: str | None = None
    replayable: bool = True
    broker_metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "dlq_version": self.dlq_version,
            "dlq_id": self.dlq_id,
            "failed_at": self.failed_at,
            "source_stage": self.source_stage.value,
            "source_stream": self.source_stream.value,
            "consumer_group": self.consumer_group,
            "failure_category": self.failure_category.value,
            "error_code": self.error_code,
            "error_message": self.error_message,
            "attempt": self.attempt,
            "tenant_id": self.tenant_id,
            "trace_id": self.trace_id,
            "idempotency_key": self.idempotency_key,
            "original_envelope": self.original_envelope,
            "replayable": self.replayable,
            "broker_metadata": self.broker_metadata,
        }
        if self.original_envelope_ref is not None:
            data["original_envelope_ref"] = self.original_envelope_ref
        return data


@dataclass(frozen=True, slots=True)
class FailureOutcome:
    """Result of applying the retry-or-DLQ policy to a failed message."""

    action: str
    broker_message_id: str
    attempt: int
