"""Unit tests for the Prometheus metrics registry and ASGI endpoint."""

from __future__ import annotations

from typing import Any

from mdr_foundation.observability.metrics import Metrics


def test_metrics_render_includes_counters_gauges_histograms() -> None:
    metrics = Metrics(namespace="test")
    metrics.counter("events_total", "Events", ("kind",)).labels(kind="x").inc()
    metrics.gauge("queue_depth", "Queue depth").set(3)
    metrics.histogram("latency_seconds", "Latency", buckets=(0.1, 1.0)).observe(0.2)

    text = metrics.render().decode("utf-8")
    assert "test_events_total" in text
    assert "test_queue_depth" in text
    assert "test_latency_seconds_bucket" in text


def test_metric_factories_are_cached() -> None:
    metrics = Metrics(namespace="test")
    assert metrics.counter("events_total", "Events") is metrics.counter("events_total", "Events")


async def test_metrics_asgi_endpoint_returns_prometheus_text() -> None:
    metrics = Metrics(namespace="test")
    metrics.counter("events_total", "Events").inc()
    sent: list[dict[str, Any]] = []

    async def send(message: dict[str, Any]) -> None:
        sent.append(message)

    async def receive() -> dict[str, Any]:
        return {"type": "http.request"}

    await metrics.metrics_asgi({"type": "http", "method": "GET", "path": "/metrics"}, receive, send)

    assert sent[0]["type"] == "http.response.start"
    assert sent[0]["status"] == 200
    headers = dict(sent[0]["headers"])
    assert headers[b"content-type"].decode().startswith("text/plain")
    assert sent[1]["type"] == "http.response.body"
    assert b"test_events_total" in sent[1]["body"]
