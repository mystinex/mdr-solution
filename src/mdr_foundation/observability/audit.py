"""Durable security/audit boundary, kept separate from operational logging."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Protocol


@dataclass(frozen=True, slots=True)
class AuditRecord:
    """Immutable audit event; persists to durable audit storage, not logs."""

    action: str
    tenant_id: str
    actor: str
    occurred_at: str
    trace_id: str | None = None
    event_id: str | None = None
    details: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "details", MappingProxyType(dict(self.details)))


class AuditTrail(Protocol):
    async def append(self, record: AuditRecord) -> None: ...


class InMemoryAuditTrail:
    """Test/dev audit sink; production uses the durable domain audit tables."""

    def __init__(self) -> None:
        self._records: list[AuditRecord] = []

    async def append(self, record: AuditRecord) -> None:
        self._records.append(record)

    @property
    def records(self) -> tuple[AuditRecord, ...]:
        return tuple(self._records)
