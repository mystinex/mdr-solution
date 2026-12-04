"""Unit tests for secret references and local/dev secret managers."""

from __future__ import annotations

import pytest

from mdr_foundation.security.secrets import (
    EnvSecretManager,
    InMemorySecretManager,
    InvalidSecretRefError,
    SecretNotFoundError,
    secret_name,
)


def test_secret_name_parses_supported_references() -> None:
    assert secret_name("env:DB_PASSWORD") == "DB_PASSWORD"
    assert secret_name("env://DB_PASSWORD") == "DB_PASSWORD"
    assert secret_name("memory:API_TOKEN") == "API_TOKEN"
    assert secret_name("DB_PASSWORD") == "DB_PASSWORD"


def test_invalid_secret_references_are_rejected() -> None:
    with pytest.raises(InvalidSecretRefError):
        secret_name("vault:DB_PASSWORD")
    with pytest.raises(InvalidSecretRefError):
        secret_name("env:not a name")


async def test_env_secret_manager_resolves_prefixed_secret() -> None:
    manager = EnvSecretManager(
        prefix="MDR_SECRET_",
        environ={"MDR_SECRET_DB_PASSWORD": "s3cret"},
    )
    assert await manager.resolve("env:DB_PASSWORD") == "s3cret"
    assert await manager.resolve("DB_PASSWORD") == "s3cret"
    assert await manager.resolve("env:MDR_SECRET_DB_PASSWORD") == "s3cret"

    with pytest.raises(SecretNotFoundError):
        await manager.resolve("env:MISSING")


async def test_in_memory_secret_manager() -> None:
    manager = InMemorySecretManager({"API_TOKEN": "token-1"})
    assert await manager.resolve("memory:API_TOKEN") == "token-1"
    with pytest.raises(SecretNotFoundError):
        await manager.resolve("memory:MISSING")
