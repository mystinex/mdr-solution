"""Unit tests for the durable audit boundary."""

from __future__ import annotations

from dataclasses import FrozenInstanceError

import pytest

from mdr_foundation.observability.audit import AuditRecord, InMemoryAuditTrail


async def test_audit_trail_is_separate_from_logging_and_immutable() -> None:
    trail = InMemoryAuditTrail()
    record = AuditRecord(
        action="retroactive_mitre_tag",
        tenant_id="tenant-a",
        actor="analyst-1",
        occurred_at="2026-12-04T00:00:00.000Z",
        trace_id="trace-1",
        event_id="event-1",
        details={"technique_id": "T1543.003"},
    )
    await trail.append(record)

    assert trail.records == (record,)
    with pytest.raises(FrozenInstanceError):
        record.action = "changed"  # type: ignore[misc]
    with pytest.raises(TypeError):
        record.details["technique_id"] = "changed"  # type: ignore[index]
