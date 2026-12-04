"""Canonical stream policies from ``contracts/persistence/redis-key-layout``.

Values mirror ``contracts/fixtures/persistence/redis-key-layout.valid-full.json``
(consumer groups, bounded MAXLEN, delivery attempts, XAUTOCLAIM idle threshold).
"""

from __future__ import annotations

from dataclasses import dataclass

from mdr_foundation.broker.models import StreamName


@dataclass(frozen=True, slots=True)
class StreamPolicy:
    logical_stream: StreamName
    consumer_groups: tuple[str, ...]
    maxlen: int
    max_delivery_attempts: int
    claim_idle_ms: int
    dlq_logical_stream: StreamName = StreamName.DLQ
    trim_strategy: str = "approx_maxlen"


DEFAULT_STREAM_POLICIES: dict[StreamName, StreamPolicy] = {
    StreamName.SILVER_INGEST: StreamPolicy(
        logical_stream=StreamName.SILVER_INGEST,
        consumer_groups=("cg.ingestion-normalizer",),
        maxlen=100_000,
        max_delivery_attempts=5,
        claim_idle_ms=60_000,
    ),
    StreamName.GOLD_DETECT: StreamPolicy(
        logical_stream=StreamName.GOLD_DETECT,
        consumer_groups=("cg.detection-engine",),
        maxlen=100_000,
        max_delivery_attempts=5,
        claim_idle_ms=60_000,
    ),
    StreamName.PATTERN_SIGNALS: StreamPolicy(
        logical_stream=StreamName.PATTERN_SIGNALS,
        consumer_groups=("cg.correlation-engine",),
        maxlen=100_000,
        max_delivery_attempts=5,
        claim_idle_ms=60_000,
    ),
    StreamName.GOLD_CORRELATE: StreamPolicy(
        logical_stream=StreamName.GOLD_CORRELATE,
        consumer_groups=("cg.correlation-engine",),
        maxlen=100_000,
        max_delivery_attempts=5,
        claim_idle_ms=60_000,
    ),
    StreamName.FINDINGS_RISK: StreamPolicy(
        logical_stream=StreamName.FINDINGS_RISK,
        consumer_groups=("cg.risk-scoring",),
        maxlen=100_000,
        max_delivery_attempts=5,
        claim_idle_ms=60_000,
    ),
    StreamName.INCIDENTS_BUILD: StreamPolicy(
        logical_stream=StreamName.INCIDENTS_BUILD,
        consumer_groups=("cg.incident-builder",),
        maxlen=100_000,
        max_delivery_attempts=5,
        claim_idle_ms=60_000,
    ),
    StreamName.NOTIFICATIONS_DISPATCH: StreamPolicy(
        logical_stream=StreamName.NOTIFICATIONS_DISPATCH,
        consumer_groups=("cg.notification-dispatch",),
        maxlen=50_000,
        max_delivery_attempts=5,
        claim_idle_ms=60_000,
    ),
    StreamName.DLQ: StreamPolicy(
        logical_stream=StreamName.DLQ,
        consumer_groups=("cg.dlq-replay",),
        maxlen=50_000,
        max_delivery_attempts=1,
        claim_idle_ms=300_000,
    ),
}


def get_policy(stream: StreamName) -> StreamPolicy:
    """Return the canonical policy for a logical stream."""

    return DEFAULT_STREAM_POLICIES[stream]
