"""OpenTelemetry tracing with W3C trace-context propagation."""

from __future__ import annotations

from collections.abc import Iterator, Mapping, MutableMapping
from contextlib import contextmanager
from typing import Any

from opentelemetry import trace
from opentelemetry.context import Context
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor, SpanExporter
from opentelemetry.trace import Span, SpanKind
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator


class Tracing:
    """Service tracer provider with inject/extract helpers for HTTP and streams."""

    def __init__(
        self,
        *,
        service: str,
        exporter: SpanExporter | None = None,
        version: str = "0.1.0",
    ) -> None:
        self._service = service
        self._provider = TracerProvider(
            resource=Resource.create({"service.name": service, "service.version": version})
        )
        if exporter is not None:
            self._provider.add_span_processor(SimpleSpanProcessor(exporter))
        self._tracer = self._provider.get_tracer(service)
        self._propagator = TraceContextTextMapPropagator()

    @property
    def service(self) -> str:
        return self._service

    def inject(self, carrier: MutableMapping[str, str]) -> MutableMapping[str, str]:
        """Inject the current trace context into a carrier (W3C traceparent)."""

        self._propagator.inject(carrier)
        return carrier

    def extract(self, carrier: Mapping[str, str]) -> Context:
        """Extract a remote trace context from a carrier."""

        return self._propagator.extract(carrier)

    @contextmanager
    def span(
        self,
        name: str,
        *,
        kind: SpanKind = SpanKind.INTERNAL,
        carrier: Mapping[str, str] | None = None,
        attributes: Mapping[str, Any] | None = None,
    ) -> Iterator[Span]:
        context = self.extract(carrier) if carrier is not None else None
        with self._tracer.start_as_current_span(
            name,
            context=context,
            kind=kind,
            attributes=dict(attributes) if attributes is not None else None,
        ) as span:
            yield span

    def current_trace_id(self) -> str | None:
        span_context = trace.get_current_span().get_span_context()
        if not span_context.is_valid:
            return None
        return f"{span_context.trace_id:032x}"

    def use_as_global(self) -> None:
        """Install this provider globally for auto-instrumentation."""

        trace.set_tracer_provider(self._provider)

    def shutdown(self) -> None:
        self._provider.shutdown()
