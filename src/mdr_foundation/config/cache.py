"""Config cache primitives from ``contracts/persistence/redis-key-layout``."""

from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class AsyncCache(Protocol):
    """Minimal async cache surface (Redis or a test double)."""

    async def get(self, key: str) -> str | None: ...

    async def set(self, key: str, value: str, ex: int | None = None) -> object: ...

    async def delete(self, key: str) -> object: ...


def build_config_cache_key(tenant_id: str, resource: str, version: str) -> str:
    """Logical key ``tenant:{tenant_id}:cfg:{resource}:{version}``."""

    return f"tenant:{tenant_id}:cfg:{resource}:{version}"


def physical_cache_key(prefix: str, logical_key: str) -> str:
    return f"{prefix}:{logical_key}" if prefix else logical_key
