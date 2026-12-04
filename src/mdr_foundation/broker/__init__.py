"""Broker-agnostic messaging for the MDR Phase 1 platform.

Domain services depend only on ``MessageBroker`` and the canonical envelope
models; the Redis Streams adapter is one interchangeable implementation
(ADR-0007). Kafka/Event Hubs is a Phase 2+ adapter behind the same interface.
"""

from mdr_foundation.broker.interface import MessageBroker
from mdr_foundation.broker.models import (
    DLQ_VERSION,
    ENVELOPE_VERSION,
    DlqEnvelope,
    FailureCategory,
    FailureOutcome,
    MessageEnvelope,
    ReceivedMessage,
    SourceStage,
    StreamName,
    utc_now_iso,
)
from mdr_foundation.broker.redis_streams import RedisStreamsBroker
from mdr_foundation.broker.retry import RetryPolicy, compute_backoff_ms
from mdr_foundation.broker.streams import (
    DEFAULT_STREAM_POLICIES,
    StreamPolicy,
    get_policy,
)

__all__ = [
    "DLQ_VERSION",
    "ENVELOPE_VERSION",
    "DEFAULT_STREAM_POLICIES",
    "DlqEnvelope",
    "FailureCategory",
    "FailureOutcome",
    "MessageBroker",
    "MessageEnvelope",
    "ReceivedMessage",
    "RedisStreamsBroker",
    "RetryPolicy",
    "SourceStage",
    "StreamName",
    "StreamPolicy",
    "compute_backoff_ms",
    "get_policy",
    "utc_now_iso",
]
