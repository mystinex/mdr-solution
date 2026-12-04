"""Unit tests for OpenTelemetry tracing and W3C propagation."""

from __future__ import annotations

from opentelemetry.sdk.trace.export.in_memory_span_exporter import (
    InMemorySpanExporter,
)
from opentelemetry.trace import SpanKind

from mdr_foundation.observability.tracing import Tracing


def test_span_injects_and_propagates_trace_context() -> None:
    exporter = InMemorySpanExporter()
    tracing = Tracing(service="svc-test", exporter=exporter)
    try:
        with tracing.span("parent") as parent:
            headers = tracing.inject({})
            parent_trace_id = tracing.current_trace_id()
            assert headers["traceparent"]

            with tracing.span(
                "child",
                kind=SpanKind.SERVER,
                carrier=headers,
                attributes={"http.method": "POST"},
            ) as child:
                child_trace_id = tracing.current_trace_id()
                assert child_trace_id == parent_trace_id

        assert parent.get_span_context().is_valid
        assert child.get_span_context().trace_id == parent.get_span_context().trace_id

        spans = exporter.get_finished_spans()
        assert {span.name for span in spans} == {"parent", "child"}
        parent_span = next(span for span in spans if span.name == "parent")
        child_span = next(span for span in spans if span.name == "child")
        assert child_span.parent is not None
        assert child_span.parent.span_id == parent_span.context.span_id
        assert child_span.attributes is not None
        assert child_span.attributes.get("http.method") == "POST"
    finally:
        tracing.shutdown()


def test_current_trace_id_is_none_outside_a_span() -> None:
    tracing = Tracing(service="svc-test")
    try:
        assert tracing.current_trace_id() is None
    finally:
        tracing.shutdown()
