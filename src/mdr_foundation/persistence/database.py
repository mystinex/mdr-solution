"""Async SQLAlchemy/asyncpg engine, sessions, transactions and retry/pool base."""

from __future__ import annotations

import asyncio
import random
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from mdr_foundation.persistence.errors import DatabaseConnectionError


@dataclass(frozen=True, slots=True)
class DatabaseRetryPolicy:
    max_attempts: int = 5
    base_delay_ms: int = 200
    max_delay_ms: int = 5_000
    jitter_ratio: float = 0.2


def compute_db_backoff_ms(
    attempt: int,
    policy: DatabaseRetryPolicy,
    *,
    random_value: float | None = None,
) -> int:
    """Bounded exponential backoff for connection retries (1-based attempt)."""

    if attempt < 1:
        raise ValueError("attempt must be >= 1")

    exponential: int = min(policy.max_delay_ms, policy.base_delay_ms * (2 ** (attempt - 1)))
    if random_value is None:
        return exponential
    if not 0.0 <= random_value <= 1.0:
        raise ValueError("random_value must be within [0, 1]")
    jitter = (random_value * 2.0 - 1.0) * policy.jitter_ratio * exponential
    return max(0, int(round(exponential + jitter)))


def normalize_dsn(dsn: str) -> str:
    """Normalize common Postgres DSNs to the asyncpg SQLAlchemy driver."""

    if dsn.startswith("postgresql+asyncpg://"):
        return dsn
    if dsn.startswith("postgresql://"):
        return "postgresql+asyncpg://" + dsn[len("postgresql://") :]
    if dsn.startswith("postgres://"):
        return "postgresql+asyncpg://" + dsn[len("postgres://") :]
    return dsn


@dataclass(frozen=True, slots=True)
class DatabaseSettings:
    dsn: str
    pool_size: int = 10
    max_overflow: int = 20
    pool_timeout: float = 30.0
    pool_recycle: int = 1_800
    connect_timeout: float = 10.0
    command_timeout: float = 30.0
    echo: bool = False


class Database:
    """Async PostgreSQL engine wrapper with bounded pool and retry connect."""

    def __init__(self, engine: AsyncEngine, *, settings: DatabaseSettings) -> None:
        self._engine = engine
        self._settings = settings
        self._session_factory = async_sessionmaker(engine, expire_on_commit=False)

    @classmethod
    def from_settings(cls, settings: DatabaseSettings) -> Database:
        engine = create_async_engine(
            normalize_dsn(settings.dsn),
            echo=settings.echo,
            pool_pre_ping=True,
            pool_size=settings.pool_size,
            max_overflow=settings.max_overflow,
            pool_timeout=settings.pool_timeout,
            pool_recycle=settings.pool_recycle,
            connect_args={
                "timeout": settings.connect_timeout,
                "command_timeout": settings.command_timeout,
            },
        )
        return cls(engine, settings=settings)

    @classmethod
    async def connect(
        cls,
        settings: DatabaseSettings,
        *,
        retry_policy: DatabaseRetryPolicy | None = None,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> Database:
        """Create a database and verify connectivity with bounded retries."""

        database = cls.from_settings(settings)
        policy = retry_policy or DatabaseRetryPolicy()
        last_error: Exception | None = None

        for attempt in range(1, policy.max_attempts + 1):
            try:
                await database.ping()
                return database
            except Exception as exc:  # noqa: BLE001 - retried and wrapped below
                last_error = exc
                if attempt >= policy.max_attempts:
                    break
                delay_ms = compute_db_backoff_ms(attempt, policy, random_value=random.random())
                await sleep(delay_ms / 1_000)

        await database.close()
        raise DatabaseConnectionError(
            f"database unreachable after {policy.max_attempts} attempts"
        ) from last_error

    @property
    def engine(self) -> AsyncEngine:
        return self._engine

    @property
    def settings(self) -> DatabaseSettings:
        return self._settings

    @asynccontextmanager
    async def session(self) -> AsyncIterator[AsyncSession]:
        async with self._session_factory() as session:
            yield session

    @asynccontextmanager
    async def transaction(self) -> AsyncIterator[AsyncSession]:
        async with self._session_factory() as session, session.begin():
            yield session

    async def ping(self) -> bool:
        async with self._engine.connect() as connection:
            result = await connection.execute(text("SELECT 1"))
            return bool(result.scalar_one() == 1)

    async def close(self) -> None:
        await self._engine.dispose()
