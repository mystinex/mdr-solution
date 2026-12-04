"""F4 baseline integration: trace -> secret -> log (redacted) -> metrics -> audit."""

from __future__ import annotations

import io
import json

import pytest
from opentelemetry.sdk.trace.export.in_memory_span_exporter import (
    InMemorySpanExporter,
)
from opentelemetry.trace import SpanKind

from mdr_foundation.observability import (
    AuditRecord,
    InMemoryAuditTrail,
    Metrics,
    Tracing,
    bind_log_context,
    clear_log_context,
    configure_logging,
    get_logger,
    reset_logging,
)
from mdr_foundation.observability.logging import REDACTED
from mdr_foundation.security import (
    InMemorySecretManager,
    TenantContext,
    bind_tenant_context,
    reset_tenant_context,
)

pytestmark = [pytest.mark.integration, pytest.mark.f4]


async def test_f4_baseline_ties_trace_secret_logs_metrics_and_audit() -> None:
    stream = io.StringIO()
    configure_logging(service="f4-it", level="INFO", stream=stream)
    exporter = InMemorySpanExporter()
    tracing = Tracing(service="f4-it", exporter=exporter)
    metrics = Metrics(namespace="f4_test")
    secrets = InMemorySecretManager({"DB_PASSWORD": "s3cret"})
    audit = InMemoryAuditTrail()
    tenant = TenantContext.from_claims({"tenant_id": "tenant-a", "sub": "user-1"})
    token = bind_tenant_context(tenant)

    try:
        with tracing.span("request", kind=SpanKind.SERVER):
            secret = await secrets.resolve("memory:DB_PASSWORD")
            bind_log_context(
                tenant_id=tenant.tenant_id,
                trace_id=tracing.current_trace_id() or "",
                event_id="event-1",
            )
            get_logger("f4-it").info("request.processed", password=secret)
            metrics.counter("requests_total", "Requests").inc()
            await audit.append(
                AuditRecord(
                    action="secret_access",
                    tenant_id=tenant.tenant_id,
                    actor=tenant.user_id or "system",
                    occurred_at="2026-12-04T00:00:00.000Z",
                    trace_id=tracing.current_trace_id(),
                    event_id="event-1",
                    details={"ref": "memory:DB_PASSWORD"},
                )
            )
        metrics.gauge("active_tenants", "Active tenants").set(1)
    finally:
        reset_tenant_context(token)
        clear_log_context()
        reset_logging()
        tracing.shutdown()

    assert secret == "s3cret"

    payload = json.loads(stream.getvalue().strip())
    assert payload["service"] == "f4-it"
    assert payload["tenant_id"] == "tenant-a"
    assert payload["trace_id"]
    assert payload["password"] == REDACTED
    assert "s3cret" not in stream.getvalue()
    assert "secret_access" not in stream.getvalue()

    assert "f4_test_requests_total" in metrics.render().decode("utf-8")
    assert "f4_test_active_tenants" in metrics.render().decode("utf-8")

    spans = exporter.get_finished_spans()
    assert len(spans) == 1
    assert spans[0].name == "request"

    assert len(audit.records) == 1
    assert audit.records[0].action == "secret_access"
    assert audit.records[0].tenant_id == "tenant-a"
