"""Prometheus metrics registry and a minimal ASGI /metrics endpoint."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)


class Metrics:
    """Service-local metrics registry; scrape via ``metrics_asgi`` or ``render``."""

    def __init__(
        self,
        *,
        registry: CollectorRegistry | None = None,
        namespace: str = "mdr",
    ) -> None:
        self._registry = registry or CollectorRegistry()
        self._namespace = namespace
        self._counters: dict[tuple[str, tuple[str, ...]], Counter] = {}
        self._gauges: dict[tuple[str, tuple[str, ...]], Gauge] = {}
        self._histograms: dict[tuple[str, tuple[str, ...]], Histogram] = {}

    @property
    def registry(self) -> CollectorRegistry:
        return self._registry

    def counter(
        self,
        name: str,
        description: str,
        labelnames: Sequence[str] = (),
    ) -> Counter:
        key = (name, tuple(labelnames))
        if key not in self._counters:
            self._counters[key] = Counter(
                name,
                description,
                labelnames=tuple(labelnames),
                namespace=self._namespace,
                registry=self._registry,
            )
        return self._counters[key]

    def gauge(
        self,
        name: str,
        description: str,
        labelnames: Sequence[str] = (),
    ) -> Gauge:
        key = (name, tuple(labelnames))
        if key not in self._gauges:
            self._gauges[key] = Gauge(
                name,
                description,
                labelnames=tuple(labelnames),
                namespace=self._namespace,
                registry=self._registry,
            )
        return self._gauges[key]

    def histogram(
        self,
        name: str,
        description: str,
        labelnames: Sequence[str] = (),
        *,
        buckets: Sequence[float] | None = None,
    ) -> Histogram:
        key = (name, tuple(labelnames))
        if key not in self._histograms:
            if buckets is None:
                self._histograms[key] = Histogram(
                    name,
                    description,
                    labelnames=tuple(labelnames),
                    namespace=self._namespace,
                    registry=self._registry,
                )
            else:
                self._histograms[key] = Histogram(
                    name,
                    description,
                    labelnames=tuple(labelnames),
                    namespace=self._namespace,
                    registry=self._registry,
                    buckets=tuple(buckets),
                )
        return self._histograms[key]

    def render(self) -> bytes:
        return generate_latest(self._registry)

    def content_type(self) -> str:
        return CONTENT_TYPE_LATEST

    async def metrics_asgi(self, scope: dict[str, Any], receive: Any, send: Any) -> None:
        """ASGI endpoint returning the Prometheus exposition text."""

        if scope.get("type") != "http":
            return
        body = self.render()
        await send(
            {
                "type": "http.response.start",
                "status": 200,
                "headers": [
                    (b"content-type", self.content_type().encode("ascii")),
                ],
            }
        )
        await send({"type": "http.response.body", "body": body})
