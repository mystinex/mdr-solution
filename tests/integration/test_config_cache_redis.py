"""Redis-backed config cache integration test (requires a live Redis 7+)."""

from __future__ import annotations

import asyncio
import os
from pathlib import Path

import pytest
import redis.asyncio as redis

from mdr_foundation.config import ConfigLoader

REPO_ROOT = Path(__file__).resolve().parents[2]
SCORING_SCHEMA = "pipeline/risk/scoring-config.schema.json"
SCORING_VALID = REPO_ROOT / "contracts/fixtures/pipeline/risk/scoring-config.valid-full.json"

pytestmark = [pytest.mark.integration, pytest.mark.f2]


async def test_config_cache_round_trip_and_expiry() -> None:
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

    key = "mdr-test:tenant:tenant-acme-001:cfg:risk-scoring:1.0.0"
    await client.delete(key)
    loader = ConfigLoader(cache=client, key_prefix="mdr-test", ttl_seconds=1)
    try:
        first = await loader.load(
            SCORING_VALID,
            schema_path=SCORING_SCHEMA,
            resource="risk-scoring",
            tenant_id="tenant-acme-001",
            version_field="config_version",
        )
        assert first.source == "file"

        second = await loader.load(
            SCORING_VALID,
            schema_path=SCORING_SCHEMA,
            resource="risk-scoring",
            tenant_id="tenant-acme-001",
            version_field="config_version",
        )
        assert second.source == "cache"

        await asyncio.sleep(1.1)
        third = await loader.load(
            SCORING_VALID,
            schema_path=SCORING_SCHEMA,
            resource="risk-scoring",
            tenant_id="tenant-acme-001",
            version_field="config_version",
        )
        assert third.source == "file"
    finally:
        await client.delete(key)
        await client.aclose()
