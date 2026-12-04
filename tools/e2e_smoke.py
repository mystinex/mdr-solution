"""End-to-end smoke: publish -> consume -> validate -> ack on one stream.

Requires the local Redis 7 dev service. Usage:
    python tools/e2e_smoke.py
"""

from __future__ import annotations

import argparse
import asyncio
import os
from uuid import uuid4

import redis.asyncio as redis
from redis.exceptions import ResponseError

from mdr_foundation.broker import (
    MessageEnvelope,
    RedisStreamsBroker,
    StreamName,
)
from mdr_foundation.contracts import ContractLoader
from mdr_foundation.testing import (
    SILVER_SCHEMA_REF,
    TENANT_A,
    StreamHarness,
    SyntheticGenerator,
)


async def run(redis_url: str) -> int:
    client = redis.from_url(
        redis_url,
        decode_responses=True,
        socket_connect_timeout=2,
        socket_timeout=2,
    )
    try:
        await client.ping()
    except Exception as exc:  # noqa: BLE001 - any connection error fails the smoke
        await client.aclose()
        print(f"e2e smoke failed: Redis unavailable at {redis_url}: {exc}")
        return 2

    broker = RedisStreamsBroker(client, key_prefix="mdr-smoke")
    harness = StreamHarness(
        broker,
        StreamName.SILVER_INGEST,
        group="cg.e2e-smoke",
        consumer="smoke-consumer",
    )
    loader = ContractLoader()
    generator = SyntheticGenerator()

    try:
        # Start the consumer group at "$" so the smoke only sees new messages.
        try:
            await client.xgroup_create(
                StreamName.SILVER_INGEST.value, harness.group, id="$", mkstream=True
            )
        except ResponseError as exc:
            if "BUSYGROUP" not in str(exc):
                raise

        tenant = TENANT_A
        silver = generator.silver_event(tenant=tenant, event_id=str(uuid4()))
        loader.validate("silver/silver-envelope.schema.json", silver)

        envelope = MessageEnvelope(
            stream=StreamName.SILVER_INGEST,
            tenant_id=tenant.tenant_id,
            trace_id=tenant.trace_id,
            idempotency_key=str(silver["idempotency_key"]),
            producer="e2e-smoke",
            schema_ref=SILVER_SCHEMA_REF,
            schema_version="1.0.0",
            payload=silver,
            partition_key=f"{tenant.tenant_id}:{tenant.device_id}",
        )
        loader.validate("messaging/messaging-envelope.schema.json", envelope.to_dict())

        await harness.publish(envelope)
        messages = await harness.consume(count=10, block_ms=1_000)
        matched = [
            message
            for message in messages
            if message.envelope.idempotency_key == envelope.idempotency_key
        ]
        if not matched:
            print("e2e smoke failed: published message was not consumed")
            return 1

        received = matched[0]
        loader.validate("silver/silver-envelope.schema.json", received.envelope.payload)
        if received.envelope.payload != silver:
            print("e2e smoke failed: consumed payload differs from published payload")
            return 1

        await harness.ack_all([received])
        print(
            "e2e smoke passed: publish -> consume -> validate -> ack "
            f"on {StreamName.SILVER_INGEST.value}"
        )
        return 0
    finally:
        await broker.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="MDR Phase 1 stream smoke test")
    parser.add_argument(
        "--redis-url",
        default=os.environ.get("REDIS_URL", "redis://localhost:6379/0"),
    )
    args = parser.parse_args()
    return asyncio.run(run(args.redis_url))


if __name__ == "__main__":
    raise SystemExit(main())
