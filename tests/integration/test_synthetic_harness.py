"""F5 synthetic generator + stream harness integration tests."""

from __future__ import annotations

import os
from uuid import uuid4

import pytest
import redis.asyncio as redis

from mdr_foundation.broker import MessageEnvelope, RedisStreamsBroker, StreamName
from mdr_foundation.contracts import ContractLoader
from mdr_foundation.testing import (
    SILVER_SCHEMA_REF,
    TENANT_A,
    TENANT_B,
    StreamHarness,
    SyntheticGenerator,
    UnsupportedSyntheticKind,
)

pytestmark = [pytest.mark.integration, pytest.mark.f5]


def test_generated_v0_payloads_validate_against_contracts() -> None:
    loader = ContractLoader()
    generator = SyntheticGenerator()

    silver = generator.build("silver", tenant=TENANT_A)
    gold = generator.build("gold", tenant=TENANT_B)
    finding = generator.build("detection_finding", tenant=TENANT_A)

    loader.validate("silver/silver-envelope.schema.json", silver)
    loader.validate("gold/gold-envelope.schema.json", gold)
    loader.validate("pipeline/detection-finding.schema.json", finding)

    assert silver["tenant_id"] == TENANT_A.tenant_id
    assert gold["tenant_id"] == TENANT_B.tenant_id
    assert silver["tenant_id"] != gold["tenant_id"]


def test_extension_points_register_and_reject_unknown_kinds() -> None:
    generator = SyntheticGenerator()
    generator.register("rag_envelope", lambda **_: {"rag": True})
    assert generator.build("rag_envelope") == {"rag": True}

    with pytest.raises(UnsupportedSyntheticKind):
        generator.build("does-not-exist")


def test_tenant_fixtures_are_distinct() -> None:
    assert TENANT_A.tenant_id != TENANT_B.tenant_id
    assert TENANT_A.agent_id != TENANT_B.agent_id
    assert TENANT_A.device_id != TENANT_B.device_id


async def test_stream_harness_round_trip_through_redis() -> None:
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

    broker = RedisStreamsBroker(client, key_prefix="mdr-test-f5")
    harness = StreamHarness(
        broker,
        StreamName.SILVER_INGEST,
        group=f"cg.test-f5-{uuid4()}",
        consumer="f5-consumer",
    )
    try:
        await client.delete(StreamName.SILVER_INGEST.value)
        await harness.prepare()

        generator = SyntheticGenerator()
        silver = generator.silver_event(tenant=TENANT_A, event_id=str(uuid4()))
        envelope = MessageEnvelope(
            stream=StreamName.SILVER_INGEST,
            tenant_id=TENANT_A.tenant_id,
            trace_id=TENANT_A.trace_id,
            idempotency_key=str(silver["idempotency_key"]),
            producer="f5-test",
            schema_ref=SILVER_SCHEMA_REF,
            schema_version="1.0.0",
            payload=silver,
            partition_key=f"{TENANT_A.tenant_id}:{TENANT_A.device_id}",
        )

        await harness.publish(envelope)
        messages = await harness.consume(count=10, block_ms=100)
        matched = [
            message
            for message in messages
            if message.envelope.idempotency_key == envelope.idempotency_key
        ]
        assert len(matched) == 1

        ContractLoader().validate("silver/silver-envelope.schema.json", matched[0].envelope.payload)
        await harness.ack_all(matched)
    finally:
        await client.delete(StreamName.SILVER_INGEST.value)
        await broker.close()
