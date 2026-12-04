"""Unit tests for the async Database base (DSN, pool, retry backoff)."""

from __future__ import annotations

import pytest

from mdr_foundation.persistence import (
    DatabaseRetryPolicy,
    DatabaseSettings,
    compute_db_backoff_ms,
    normalize_dsn,
)


def test_normalize_dsn_adds_asyncpg_driver() -> None:
    assert normalize_dsn("postgresql://u:p@h/db") == "postgresql+asyncpg://u:p@h/db"
    assert normalize_dsn("postgres://u:p@h/db") == "postgresql+asyncpg://u:p@h/db"
    assert normalize_dsn("postgresql+asyncpg://u:p@h/db") == "postgresql+asyncpg://u:p@h/db"


def test_database_settings_defaults_are_bounded() -> None:
    settings = DatabaseSettings(dsn="postgresql://u:p@h/db")
    assert settings.pool_size == 10
    assert settings.max_overflow == 20
    assert settings.pool_timeout == 30.0
    assert settings.connect_timeout == 10.0
    assert settings.command_timeout == 30.0
    assert settings.echo is False


def test_connection_backoff_is_exponential_bounded_and_jittered() -> None:
    policy = DatabaseRetryPolicy(
        max_attempts=5, base_delay_ms=100, max_delay_ms=1_000, jitter_ratio=0.2
    )
    assert compute_db_backoff_ms(1, policy) == 100
    assert compute_db_backoff_ms(2, policy) == 200
    assert compute_db_backoff_ms(9, policy) == 1_000
    assert compute_db_backoff_ms(3, policy, random_value=0.5) == 400
    assert compute_db_backoff_ms(1, policy, random_value=0.0) == 80
    assert compute_db_backoff_ms(1, policy, random_value=1.0) == 120
    with pytest.raises(ValueError):
        compute_db_backoff_ms(0, policy)
    with pytest.raises(ValueError):
        compute_db_backoff_ms(1, policy, random_value=1.5)
