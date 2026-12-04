"""Redis Streams broker integration tests (require a live Redis 7+).

Run in Codespaces / Linux with the dev services up:

    bash scripts/linux/bootstrap.sh --with-services
    bash scripts/linux/validate.sh F1 --with-services

Without Redis these tests skip cleanly so unit-only runs stay green.
"""

from __future__ import annotations

import os
from collections.abc import AsyncIterator
from uuid import uuid4

import pytest
import redis.asyncio as redis
from tests.contract_support import contract_validator

from mdr_foundation.broker import (
    FailureCategory,
    MessageEnvelope,
    RedisStreamsBroker,
    SourceStage,
    StreamName,
)

TEST_STREAMS = (StreamName.GOLD_DETECT, StreamName.DLQ)

pytestmark = [pytest.mark.integration, pytest.mark.f1]


@pytest.fixture
async def broker() -> AsyncIterator[RedisStreamsBroker]:
    url = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
    client = redis.from_url(
        url,
        decode_responses=True,
        socket_connect_timeout=1,
        socket_timeout=1,
    )
    try:
        await client.ping()
    except Exception as exc:  # noqa: BLE001 - any connection error means skip
        await client.aclose()
        pytest.skip(f"Redis not available at {url}: {exc}")

    async def purge() -> None:
        for stream in TEST_STREAMS:
            await client.delete(stream.value)
        async for key in client.scan_iter("mdr-test:tenant:*"):
            await client.delete(key)

    await purge()
    instance = RedisStreamsBroker(
        client,
        key_prefix="mdr-test",
        idempotency_ttl_seconds=300,
    )
    try:
        yield instance
    finally:
        await purge()
        await instance.close()


def _envelope(*, attempt: int = 1) -> MessageEnvelope:
    return MessageEnvelope(
        stream=StreamName.GOLD_DETECT,
        tenant_id="tenant-acme-001",
        trace_id="trace-0000000000000001",
        idempotency_key=f"idem-{uuid4()}",
        producer="integration-test",
        schema_ref="https://mdr.local/contracts/silver/silver-envelope.schema.json@1.0.0",
        schema_version="1.0.0",
        payload={"EventID": 4624, "TargetUserName": "alice"},
        partition_key="tenant-acme-001:win-endpoint-0001",
        attempt=attempt,
    )


async def test_publish_consume_ack_round_trip(broker: RedisStreamsBroker) -> None:
    group = "cg.test-roundtrip"
    await broker.ensure_group(StreamName.GOLD_DETECT, group)
    envelope = _envelope()

    broker_id = await broker.publish(envelope)
    received = await broker.consume(
        StreamName.GOLD_DETECT, group, "consumer-1", count=10, block_ms=50
    )

    assert len(received) == 1
    assert received[0].broker_message_id == broker_id
    assert received[0].envelope == envelope
    assert received[0].envelope.partition_key == "tenant-acme-001:win-endpoint-0001"

    await broker.ack(received[0])
    assert (
        await broker.consume(StreamName.GOLD_DETECT, group, "consumer-1", count=10, block_ms=50)
        == []
    )


async def test_idempotency_claim_is_first_wins_and_tenant_scoped(
    broker: RedisStreamsBroker,
) -> None:
    key = f"idem-{uuid4()}"
    assert await broker.claim_idempotency("tenant-a", SourceStage.DETECTION, key) is True
    assert await broker.claim_idempotency("tenant-a", SourceStage.DETECTION, key) is False
    assert await broker.claim_idempotency("tenant-b", SourceStage.DETECTION, key) is True

    tenant_a_key = f"mdr-test:tenant:tenant-a:idem:detection:{key}"
    tenant_b_key = f"mdr-test:tenant:tenant-b:idem:detection:{key}"
    assert await broker.client.exists(tenant_a_key) == 1
    assert await broker.client.exists(tenant_b_key) == 1


async def test_claim_stale_recovers_unacknowledged_message(
    broker: RedisStreamsBroker,
) -> None:
    group = "cg.test-redeliver"
    await broker.ensure_group(StreamName.GOLD_DETECT, group)
    envelope = _envelope()
    await broker.publish(envelope)

    first = await broker.consume(StreamName.GOLD_DETECT, group, "consumer-1", count=10, block_ms=50)
    assert len(first) == 1

    claimed = await broker.claim_stale(
        StreamName.GOLD_DETECT, group, "consumer-2", min_idle_ms=0, count=10
    )
    assert len(claimed) == 1
    assert claimed[0].broker_message_id == first[0].broker_message_id
    assert claimed[0].envelope == envelope
    assert claimed[0].consumer == "consumer-2"

    await broker.ack(claimed[0])
    assert (
        await broker.claim_stale(
            StreamName.GOLD_DETECT, group, "consumer-2", min_idle_ms=0, count=10
        )
        == []
    )


async def test_retry_republishes_with_incremented_attempt(
    broker: RedisStreamsBroker,
) -> None:
    group = "cg.test-retry"
    await broker.ensure_group(StreamName.GOLD_DETECT, group)
    await broker.publish(_envelope(attempt=1))

    received = await broker.consume(
        StreamName.GOLD_DETECT, group, "consumer-1", count=10, block_ms=50
    )
    assert len(received) == 1

    outcome = await broker.retry_or_dlq(
        received[0],
        source_stage=SourceStage.DETECTION,
        failure_category=FailureCategory.DOWNSTREAM_UNAVAILABLE,
        error_code="E_TEMP",
        error_message="temporary downstream failure",
        retryable=True,
    )
    assert outcome.action == "retried"
    assert outcome.attempt == 2

    retried = await broker.consume(
        StreamName.GOLD_DETECT, group, "consumer-1", count=10, block_ms=50
    )
    assert len(retried) == 1
    assert retried[0].envelope.attempt == 2
    assert retried[0].envelope.redelivered is True
    assert retried[0].envelope.payload == received[0].envelope.payload


async def test_retry_exhaustion_routes_to_dlq(broker: RedisStreamsBroker) -> None:
    working_group = "cg.test-dlq-source"
    dlq_group = "cg.test-dlq-read"
    await broker.ensure_group(StreamName.GOLD_DETECT, working_group)
    await broker.ensure_group(StreamName.DLQ, dlq_group)

    envelope = _envelope(attempt=5)
    await broker.publish(envelope)
    received = await broker.consume(
        StreamName.GOLD_DETECT, working_group, "consumer-1", count=10, block_ms=50
    )
    assert len(received) == 1

    outcome = await broker.retry_or_dlq(
        received[0],
        source_stage=SourceStage.DETECTION,
        failure_category=FailureCategory.DETECTION_ERROR,
        error_code="E_PERMANENT",
        error_message="pattern evaluation failed",
        retryable=True,
    )
    assert outcome.action == "dead_lettered"

    dlq_messages = await broker.consume(
        StreamName.DLQ, dlq_group, "consumer-dlq", count=10, block_ms=50
    )
    assert len(dlq_messages) == 1

    transport = dlq_messages[0].envelope
    contract_validator("messaging/messaging-envelope.schema.json").validate(transport.to_dict())
    body = transport.payload
    contract_validator("pipeline/dlq-envelope.schema.json").validate(body)
    assert body["source_stream"] == "mdr.gold.detect"
    assert body["failure_category"] == "detection_error"
    assert body["original_envelope"]["message_id"] == envelope.message_id
    assert body["attempt"] == 5

    await broker.ack(dlq_messages[0])


async def test_consumer_groups_receive_independently(broker: RedisStreamsBroker) -> None:
    group_a = "cg.test-a"
    group_b = "cg.test-b"
    await broker.ensure_group(StreamName.GOLD_DETECT, group_a)
    await broker.ensure_group(StreamName.GOLD_DETECT, group_b)
    await broker.publish(_envelope())

    a = await broker.consume(StreamName.GOLD_DETECT, group_a, "consumer-a", count=10, block_ms=50)
    b = await broker.consume(StreamName.GOLD_DETECT, group_b, "consumer-b", count=10, block_ms=50)
    assert len(a) == 1
    assert len(b) == 1
    assert a[0].envelope.message_id == b[0].envelope.message_id

    await broker.ack(a[0])
    await broker.ack(b[0])
