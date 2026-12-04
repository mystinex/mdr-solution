"""Broker-agnostic messaging interface.

Domain services publish and consume canonical envelopes through this interface
only. Adapters (Redis Streams today, Kafka/Event Hubs in Phase 2+) own all
broker primitives and must not leak them into domain code (ADR-0007).
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from mdr_foundation.broker.models import (
    DlqEnvelope,
    FailureCategory,
    FailureOutcome,
    MessageEnvelope,
    ReceivedMessage,
    SourceStage,
    StreamName,
)


class MessageBroker(ABC):
    """Publish/consume contract with post-persistence acknowledgement."""

    @abstractmethod
    async def publish(self, envelope: MessageEnvelope) -> str:
        """Publish an envelope and return the broker delivery id."""

    @abstractmethod
    async def ensure_group(self, stream: StreamName, group: str) -> None:
        """Create the consumer group if it does not exist (idempotent)."""

    @abstractmethod
    async def consume(
        self,
        stream: StreamName,
        group: str,
        consumer: str,
        *,
        count: int = 10,
        block_ms: int = 1000,
    ) -> list[ReceivedMessage]:
        """Read new messages for a consumer; acknowledgement is explicit."""

    @abstractmethod
    async def ack(self, message: ReceivedMessage) -> None:
        """Acknowledge after durable persistence/publication by the consumer."""

    @abstractmethod
    async def claim_stale(
        self,
        stream: StreamName,
        group: str,
        consumer: str,
        *,
        min_idle_ms: int | None = None,
        count: int = 10,
    ) -> list[ReceivedMessage]:
        """Claim pending messages from stalled/crashed consumers (XAUTOCLAIM)."""

    @abstractmethod
    async def claim_idempotency(
        self,
        tenant_id: str,
        stage: SourceStage | str,
        idempotency_key: str,
        *,
        ttl_seconds: int | None = None,
    ) -> bool:
        """Atomically claim an idempotency key; ``True`` means first delivery."""

    @abstractmethod
    async def to_dlq(
        self,
        message: ReceivedMessage,
        *,
        source_stage: SourceStage,
        failure_category: FailureCategory,
        error_code: str,
        error_message: str,
        broker_metadata: dict[str, object] | None = None,
    ) -> DlqEnvelope:
        """Route a failed message to the DLQ and acknowledge the original."""

    @abstractmethod
    async def retry_or_dlq(
        self,
        message: ReceivedMessage,
        *,
        source_stage: SourceStage,
        failure_category: FailureCategory,
        error_code: str,
        error_message: str,
        retryable: bool = True,
        max_attempts: int | None = None,
    ) -> FailureOutcome:
        """Retry with a bumped attempt, or dead-letter after exhaustion."""

    @abstractmethod
    async def close(self) -> None:
        """Release adapter resources."""
