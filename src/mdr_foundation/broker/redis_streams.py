"""Redis Streams adapter for the broker-agnostic ``MessageBroker`` interface.

Implements the Phase 1 MVP rules from ``contracts/persistence/redis-key-layout``:
explicit consumer groups, bounded MAXLEN trimming, XAUTOCLAIM recovery,
SET NX EX idempotency and DLQ routing. Redis primitives never leak into domain
code; Kafka/Event Hubs is a future adapter behind the same interface.
"""

from __future__ import annotations

from typing import Any

from redis.asyncio import Redis
from redis.exceptions import ResponseError

from mdr_foundation.broker.interface import MessageBroker
from mdr_foundation.broker.keys import apply_key_prefix, build_idempotency_key
from mdr_foundation.broker.models import (
    DlqEnvelope,
    FailureCategory,
    FailureOutcome,
    MessageEnvelope,
    ReceivedMessage,
    SourceStage,
    StreamName,
)
from mdr_foundation.broker.retry import RetryPolicy
from mdr_foundation.broker.streams import DEFAULT_STREAM_POLICIES, StreamPolicy

DLQ_SCHEMA_REF = "https://mdr.local/contracts/pipeline/dlq-envelope.schema.json@0.1.0"
DLQ_SCHEMA_VERSION = "0.1.0"


def _as_str(value: object) -> str:
    if isinstance(value, bytes):
        return value.decode("utf-8")
    return str(value)


class RedisStreamsBroker(MessageBroker):
    """Redis Streams implementation of ``MessageBroker``."""

    def __init__(
        self,
        client: Redis,
        *,
        key_prefix: str = "mdr",
        policies: dict[StreamName, StreamPolicy] | None = None,
        idempotency_ttl_seconds: int = 86_400,
        retry_policy: RetryPolicy | None = None,
    ) -> None:
        self._client = client
        self._key_prefix = key_prefix
        self._policies = policies or DEFAULT_STREAM_POLICIES
        self._idempotency_ttl_seconds = idempotency_ttl_seconds
        self._retry_policy = retry_policy or RetryPolicy()

    @classmethod
    def from_url(
        cls,
        url: str,
        *,
        key_prefix: str = "mdr",
        idempotency_ttl_seconds: int = 86_400,
        retry_policy: RetryPolicy | None = None,
    ) -> RedisStreamsBroker:
        client = Redis.from_url(url, decode_responses=True)
        return cls(
            client,
            key_prefix=key_prefix,
            idempotency_ttl_seconds=idempotency_ttl_seconds,
            retry_policy=retry_policy,
        )

    @property
    def client(self) -> Redis:
        """Expose the underlying client for health checks and test cleanup."""

        return self._client

    def _policy(self, stream: StreamName) -> StreamPolicy:
        return self._policies.get(stream, DEFAULT_STREAM_POLICIES[stream])

    def _parse_entries(
        self,
        entries: list[Any],
        group: str,
        consumer: str,
    ) -> list[ReceivedMessage]:
        messages: list[ReceivedMessage] = []
        for entry in entries:
            broker_id, fields = entry[0], entry[1]
            if fields is None:
                continue
            wire = fields.get("envelope") if isinstance(fields, dict) else None
            if wire is None:
                continue
            messages.append(
                ReceivedMessage(
                    envelope=MessageEnvelope.from_wire(wire),
                    broker_message_id=_as_str(broker_id),
                    consumer_group=group,
                    consumer=consumer,
                )
            )
        return messages

    async def publish(self, envelope: MessageEnvelope) -> str:
        policy = self._policy(envelope.stream)
        broker_id = await self._client.xadd(
            envelope.stream.value,
            {"envelope": envelope.to_wire()},
            maxlen=policy.maxlen,
            approximate=policy.trim_strategy == "approx_maxlen",
        )
        return _as_str(broker_id)

    async def ensure_group(self, stream: StreamName, group: str) -> None:
        try:
            await self._client.xgroup_create(stream.value, group, id="0", mkstream=True)
        except ResponseError as exc:
            if "BUSYGROUP" not in str(exc):
                raise

    async def consume(
        self,
        stream: StreamName,
        group: str,
        consumer: str,
        *,
        count: int = 10,
        block_ms: int = 1000,
    ) -> list[ReceivedMessage]:
        response = await self._client.xreadgroup(
            group,
            consumer,
            {stream.value: ">"},
            count=count,
            block=block_ms,
        )
        if not response:
            return []

        # redis-py returns XREADGROUP as a dict in some versions and as a list
        # of [stream_name, entries] pairs in others (RESP2). Normalize both.
        if isinstance(response, dict):
            stream_entries = list(response.values())
        elif isinstance(response, (list, tuple)):
            stream_entries = [
                item[1] for item in response if isinstance(item, (list, tuple)) and len(item) >= 2
            ]
        else:
            return []

        messages: list[ReceivedMessage] = []
        for entries in stream_entries:
            messages.extend(self._parse_entries(entries, group, consumer))
        return messages

    async def ack(self, message: ReceivedMessage) -> None:
        await self._client.xack(
            message.envelope.stream.value,
            message.consumer_group,
            message.broker_message_id,
        )

    async def claim_stale(
        self,
        stream: StreamName,
        group: str,
        consumer: str,
        *,
        min_idle_ms: int | None = None,
        count: int = 10,
    ) -> list[ReceivedMessage]:
        idle = self._policy(stream).claim_idle_ms if min_idle_ms is None else min_idle_ms
        result = await self._client.xautoclaim(
            stream.value,
            group,
            consumer,
            idle,
            start_id="0-0",
            count=count,
        )
        if not isinstance(result, (list, tuple)) or len(result) < 2:
            return []
        entries = result[1]
        if not entries:
            return []
        return self._parse_entries(entries, group, consumer)

    async def claim_idempotency(
        self,
        tenant_id: str,
        stage: SourceStage | str,
        idempotency_key: str,
        *,
        ttl_seconds: int | None = None,
    ) -> bool:
        logical = build_idempotency_key(tenant_id, stage, idempotency_key)
        physical = apply_key_prefix(self._key_prefix, logical)
        ttl = self._idempotency_ttl_seconds if ttl_seconds is None else ttl_seconds
        claimed = await self._client.set(physical, "1", nx=True, ex=ttl)
        return bool(claimed)

    async def _publish_dlq(
        self,
        message: ReceivedMessage,
        *,
        source_stage: SourceStage,
        failure_category: FailureCategory,
        error_code: str,
        error_message: str,
        broker_metadata: dict[str, object] | None = None,
    ) -> tuple[DlqEnvelope, str]:
        envelope = message.envelope
        metadata: dict[str, object] = {
            "stream": envelope.stream.value,
            "broker_message_id": message.broker_message_id,
            "consumer_group": message.consumer_group,
            "consumer": message.consumer,
        }
        if broker_metadata:
            metadata.update(broker_metadata)

        dlq = DlqEnvelope(
            source_stage=source_stage,
            source_stream=envelope.stream,
            consumer_group=message.consumer_group,
            failure_category=failure_category,
            error_code=error_code,
            error_message=error_message,
            attempt=envelope.attempt,
            tenant_id=envelope.tenant_id,
            trace_id=envelope.trace_id,
            idempotency_key=envelope.idempotency_key,
            original_envelope=envelope.to_dict(),
            broker_metadata=metadata,
        )
        transport = MessageEnvelope(
            stream=StreamName.DLQ,
            tenant_id=envelope.tenant_id,
            trace_id=envelope.trace_id,
            idempotency_key=f"{envelope.tenant_id}:{dlq.dlq_id}:dlq",
            producer=message.consumer_group,
            schema_ref=DLQ_SCHEMA_REF,
            schema_version=DLQ_SCHEMA_VERSION,
            payload=dlq.to_dict(),
            original_stream=envelope.stream,
            partition_key=envelope.partition_key,
        )
        broker_id = await self.publish(transport)
        await self.ack(message)
        return dlq, broker_id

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
        dlq, _ = await self._publish_dlq(
            message,
            source_stage=source_stage,
            failure_category=failure_category,
            error_code=error_code,
            error_message=error_message,
            broker_metadata=broker_metadata,
        )
        return dlq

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
        policy = self._policy(message.envelope.stream)
        limit = policy.max_delivery_attempts if max_attempts is None else max_attempts
        attempt = message.envelope.attempt

        if retryable and attempt < limit:
            retried = message.envelope.next_attempt()
            broker_id = await self.publish(retried)
            await self.ack(message)
            return FailureOutcome(
                action="retried",
                broker_message_id=broker_id,
                attempt=retried.attempt,
            )

        _, broker_id = await self._publish_dlq(
            message,
            source_stage=source_stage,
            failure_category=failure_category,
            error_code=error_code,
            error_message=error_message,
        )
        return FailureOutcome(
            action="dead_lettered",
            broker_message_id=broker_id,
            attempt=attempt,
        )

    async def close(self) -> None:
        await self._client.aclose()
