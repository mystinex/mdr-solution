"""Local/test synthetic data generation (Silver/Gold/DetectionFinding v0)."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import NAMESPACE_URL, uuid5

DEFAULT_EVENT_TIME = "2026-11-25T12:34:56.789Z"
DEFAULT_COLLECTION_TIME = "2026-11-25T12:34:57.001Z"
SILVER_SCHEMA_REF = "https://mdr.local/contracts/silver/silver-envelope.schema.json@1.0.0"


@dataclass(frozen=True, slots=True)
class TenantFixture:
    name: str
    tenant_id: str
    agent_id: str
    device_id: str
    hostname: str
    user_name: str
    trace_id: str


TENANT_A = TenantFixture(
    name="tenant-a",
    tenant_id="tenant-acme-001",
    agent_id="agent-win-0001",
    device_id="win-endpoint-0001",
    hostname="WIN-EP-01",
    user_name="alice",
    trace_id="trace-0000000000000001",
)
TENANT_B = TenantFixture(
    name="tenant-b",
    tenant_id="tenant-beta-002",
    agent_id="agent-win-0002",
    device_id="win-endpoint-0002",
    hostname="WIN-EP-02",
    user_name="bob",
    trace_id="trace-0000000000000002",
)


def tenant_fixtures() -> tuple[TenantFixture, TenantFixture]:
    return (TENANT_A, TENANT_B)


class UnsupportedSyntheticKind(Exception):
    """Raised when no builder is registered for a synthetic kind."""


def _epoch_millis(timestamp: str) -> int:
    return int(datetime.fromisoformat(timestamp.replace("Z", "+00:00")).timestamp() * 1_000)


class SyntheticGenerator:
    """Deterministic synthetic Silver/Gold/DetectionFinding builder.

    Extension points are provided for RAG envelope, RiskAssessment, Incident,
    notification dispatch/notification and DeliveryStatus; later phases register
    builders without changing consumers.
    """

    BUILTIN_KINDS = ("silver", "gold", "detection_finding")
    EXTENSION_KINDS = (
        "rag_envelope",
        "risk_assessment",
        "incident",
        "notification_dispatch",
        "notification",
        "delivery_status",
    )

    def __init__(
        self,
        tenants: Sequence[TenantFixture] | None = None,
    ) -> None:
        self._tenants = tuple(tenants) if tenants is not None else tenant_fixtures()
        if not self._tenants:
            raise ValueError("at least one tenant fixture is required")
        self._sequence = 0
        self._builders: dict[str, Callable[..., dict[str, Any]]] = {
            "silver": self.silver_event,
            "gold": self.gold_event,
            "detection_finding": self.detection_finding,
        }

    @property
    def tenants(self) -> tuple[TenantFixture, ...]:
        return self._tenants

    def tenant(self, index: int = 0) -> TenantFixture:
        return self._tenants[index]

    def _next_id(self, tenant: TenantFixture, kind: str) -> str:
        self._sequence += 1
        return str(uuid5(NAMESPACE_URL, f"{tenant.tenant_id}:{kind}:{self._sequence}"))

    def silver_event(
        self,
        *,
        tenant: TenantFixture | None = None,
        event_id: str | None = None,
        event_time: str = DEFAULT_EVENT_TIME,
        collection_time: str = DEFAULT_COLLECTION_TIME,
        source_event_id: int = 4624,
        user_name: str | None = None,
    ) -> dict[str, Any]:
        owner = tenant or self.tenant(0)
        resolved_event_id = event_id or self._next_id(owner, "silver")
        return {
            "silver_version": "1.0.0",
            "tenant_id": owner.tenant_id,
            "agent_id": owner.agent_id,
            "device_id": owner.device_id,
            "event_id": resolved_event_id,
            "event_time": event_time,
            "collection_time": collection_time,
            "priority": "P1",
            "trace_id": owner.trace_id,
            "idempotency_key": f"idem-{resolved_event_id}",
            "source_provenance": {
                "os_type": "windows",
                "collector_channel": "Security",
                "provider": "Microsoft-Windows-Security-Auditing",
                "source_event_id": source_event_id,
            },
            "payload": {
                "EventID": source_event_id,
                "TargetUserName": user_name or owner.user_name,
            },
        }

    def gold_event(
        self,
        *,
        tenant: TenantFixture | None = None,
        event_id: str | None = None,
        event_time: str = DEFAULT_EVENT_TIME,
        ingest_time: str = DEFAULT_COLLECTION_TIME,
        source_event_id: int = 4624,
        user_name: str | None = None,
    ) -> dict[str, Any]:
        owner = tenant or self.tenant(0)
        resolved_event_id = event_id or self._next_id(owner, "gold")
        return {
            "wrapper_version": "1.0.0",
            "tenant_id": owner.tenant_id,
            "agent_id": owner.agent_id,
            "device_id": owner.device_id,
            "event_id": resolved_event_id,
            "trace_id": owner.trace_id,
            "idempotency_key": f"idem-{resolved_event_id}",
            "event_time": event_time,
            "ingest_time": ingest_time,
            "mapping_status": "mapped",
            "source_provenance": {
                "os_type": "windows",
                "collector_channel": "Security",
                "provider": "Microsoft-Windows-Security-Auditing",
                "source_event_id": source_event_id,
                "ocsf_version": "1.3.0",
            },
            "pipeline_context": {},
            "ocsf_event": {
                "category_uid": 3,
                "category_name": "Identity & Access Management",
                "class_uid": 3002,
                "class_name": "Authentication",
                "activity_id": 1,
                "activity_name": "Logon",
                "type_uid": 300201,
                "time": _epoch_millis(event_time),
                "timezone_offset": 0,
                "severity_id": 1,
                "status_id": 1,
                "metadata": {
                    "version": "1.3.0",
                    "product": {"name": "MDR Agent", "vendor_name": "Acme"},
                    "uid": str(uuid5(NAMESPACE_URL, f"{owner.tenant_id}:{resolved_event_id}:ocsf")),
                },
                "device": {
                    "uid": owner.device_id,
                    "hostname": owner.hostname,
                    "os": {"type": "Windows"},
                },
            },
        }

    def detection_finding(
        self,
        *,
        tenant: TenantFixture | None = None,
        finding_id: str | None = None,
        event_id: str | None = None,
        detected_at: str = DEFAULT_COLLECTION_TIME,
        origin_type: str = "single_pattern",
    ) -> dict[str, Any]:
        owner = tenant or self.tenant(0)
        resolved_finding_id = finding_id or self._next_id(owner, "finding")
        resolved_event_id = event_id or self._next_id(owner, "gold")
        return {
            "finding_id": resolved_finding_id,
            "tenant_id": owner.tenant_id,
            "agent_id": owner.agent_id,
            "device_id": owner.device_id,
            "event_ids": [resolved_event_id],
            "trace_id": owner.trace_id,
            "idempotency_key": f"idem-finding-{resolved_finding_id}",
            "origin_type": origin_type,
            "detection_confidence": 0.7,
            "severity_id": 3,
            "rule_refs": [
                {"stage": "event_template", "id": "ET-WIN-4624", "version": "1.0.0"},
                {"stage": "pattern_template", "id": "PT-LOGON-001", "version": "1.0.0"},
            ],
            "evidence_refs": [{"gold_event_id": resolved_event_id}],
            "detected_at": detected_at,
            "pipeline_context": {},
        }

    def register(
        self,
        kind: str,
        builder: Callable[..., dict[str, Any]],
    ) -> None:
        """Register a later-phase synthetic builder (RAG/risk/incident/notification)."""

        self._builders[kind] = builder

    def build(self, kind: str, **kwargs: Any) -> dict[str, Any]:
        builder = self._builders.get(kind)
        if builder is None:
            raise UnsupportedSyntheticKind(
                f"unsupported synthetic kind {kind!r}; builtins={self.BUILTIN_KINDS}, "
                f"extension points={self.EXTENSION_KINDS}"
            )
        return builder(**kwargs)
