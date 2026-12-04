"""Unit tests for the versioned config loader and tenant-scoped cache."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from pydantic import BaseModel

from mdr_foundation.config import (
    ConfigLoader,
    ConfigValidationError,
    ConfigVersionError,
)
from mdr_foundation.contracts import ContractLoader, ContractVersionError

REPO_ROOT = Path(__file__).resolve().parents[2]
SCORING_SCHEMA = "pipeline/risk/scoring-config.schema.json"
SCORING_VALID = REPO_ROOT / "contracts/fixtures/pipeline/risk/scoring-config.valid-full.json"
SCORING_INVALID = (
    REPO_ROOT / "contracts/fixtures/pipeline/risk/scoring-config.invalid-missing-factors.json"
)
DETECTION_SCHEMA = "pipeline/config/detection-content-config.schema.json"
DETECTION_VALID = (
    REPO_ROOT / "contracts/fixtures/pipeline/config/detection-content-config.valid-full.json"
)


class Clock:
    def __init__(self) -> None:
        self.value = 1_000.0

    def __call__(self) -> float:
        return self.value

    def advance(self, seconds: float) -> None:
        self.value += seconds


class FakeCache:
    def __init__(self, clock: Clock | None = None) -> None:
        self._clock = clock or Clock()
        self._store: dict[str, tuple[str, float | None]] = {}
        self.get_calls: list[str] = []
        self.set_calls: list[tuple[str, int | None]] = []

    async def get(self, key: str) -> str | None:
        self.get_calls.append(key)
        item = self._store.get(key)
        if item is None:
            return None
        value, expires_at = item
        if expires_at is not None and self._clock() >= expires_at:
            del self._store[key]
            return None
        return value

    async def set(self, key: str, value: str, ex: int | None = None) -> object:
        self.set_calls.append((key, ex))
        expires_at = self._clock() + ex if ex is not None else None
        self._store[key] = (value, expires_at)
        return True

    async def delete(self, key: str) -> object:
        return 1 if self._store.pop(key, None) is not None else 0


def _scoring_loader(cache: FakeCache | None = None, **kwargs: Any) -> ConfigLoader:
    return ConfigLoader(cache=cache, **kwargs)


async def test_load_valid_config_and_write_tenant_scoped_cache_key() -> None:
    cache = FakeCache()
    loader = _scoring_loader(cache, ttl_seconds=300)

    document = await loader.load(
        SCORING_VALID,
        schema_path=SCORING_SCHEMA,
        resource="risk-scoring",
        tenant_id="tenant-acme-001",
        version_field="config_version",
    )

    assert document.version == "1.0.0"
    assert document.source == "file"
    assert document.data["config_id"] == "cfg-risk-default"
    assert cache.set_calls == [("mdr:tenant:tenant-acme-001:cfg:risk-scoring:1.0.0", 300)]


async def test_cache_hit_returns_cache_source_without_rewriting() -> None:
    cache = FakeCache()
    loader = _scoring_loader(cache)
    key = "mdr:tenant:tenant-acme-001:cfg:risk-scoring:1.0.0"
    await cache.set(key, SCORING_VALID.read_text(encoding="utf-8"), ex=300)
    assert len(cache.set_calls) == 1

    document = await loader.load(
        SCORING_VALID,
        schema_path=SCORING_SCHEMA,
        resource="risk-scoring",
        tenant_id="tenant-acme-001",
        version_field="config_version",
    )

    assert document.source == "cache"
    assert len(cache.set_calls) == 1


async def test_cache_expiry_falls_back_to_file_and_refreshes() -> None:
    clock = Clock()
    cache = FakeCache(clock)
    loader = _scoring_loader(cache, ttl_seconds=5)

    first = await loader.load(
        SCORING_VALID,
        schema_path=SCORING_SCHEMA,
        resource="risk-scoring",
        tenant_id="tenant-acme-001",
        version_field="config_version",
    )
    assert first.source == "file"
    assert len(cache.set_calls) == 1

    clock.advance(6)
    second = await loader.load(
        SCORING_VALID,
        schema_path=SCORING_SCHEMA,
        resource="risk-scoring",
        tenant_id="tenant-acme-001",
        version_field="config_version",
    )
    assert second.source == "file"
    assert len(cache.set_calls) == 2


async def test_invalid_config_is_rejected() -> None:
    loader = _scoring_loader(FakeCache())
    with pytest.raises(ConfigValidationError):
        await loader.load(
            SCORING_INVALID,
            schema_path=SCORING_SCHEMA,
            resource="risk-scoring",
            version_field="config_version",
        )


async def test_missing_version_field_is_rejected() -> None:
    loader = _scoring_loader(FakeCache())
    with pytest.raises(ConfigVersionError):
        await loader.load(
            SCORING_VALID,
            schema_path=SCORING_SCHEMA,
            resource="risk-scoring",
            version_field="does_not_exist",
        )


async def test_config_with_different_version_field_name() -> None:
    loader = _scoring_loader(FakeCache())
    document = await loader.load(
        DETECTION_VALID,
        schema_path=DETECTION_SCHEMA,
        resource="detection-content",
        tenant_id="tenant-acme-001",
    )
    assert document.version == "1.0.0"
    assert document.data["config_type"] == "sensitive_accounts"


async def test_unsupported_schema_version_is_rejected() -> None:
    pinned = ContractLoader(expected_versions={SCORING_SCHEMA: "9.9.9"})
    loader = ConfigLoader(contract_loader=pinned)
    with pytest.raises(ContractVersionError):
        await loader.load(
            SCORING_VALID,
            schema_path=SCORING_SCHEMA,
            resource="risk-scoring",
            version_field="config_version",
        )


async def test_load_model_returns_pydantic_model() -> None:
    loader = _scoring_loader(FakeCache())
    model = await loader.load_model(
        SCORING_VALID,
        schema_path=SCORING_SCHEMA,
        resource="risk-scoring",
        tenant_id="tenant-acme-001",
        version_field="config_version",
    )
    assert isinstance(model, BaseModel)
    assert model.model_dump()["config_id"] == "cfg-risk-default"


async def test_cache_is_bypassed_when_disabled() -> None:
    cache = FakeCache()
    loader = _scoring_loader(cache)
    document = await loader.load(
        SCORING_VALID,
        schema_path=SCORING_SCHEMA,
        resource="risk-scoring",
        version_field="config_version",
        use_cache=False,
    )
    assert document.source == "file"
    assert cache.get_calls == []
    assert cache.set_calls == []
