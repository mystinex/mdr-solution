"""PostgreSQL persistence integration tests (require a live Postgres 16+)."""

from __future__ import annotations

import os
from collections.abc import AsyncIterator
from uuid import uuid4

import pytest
from sqlalchemy import MetaData, select, text

from mdr_foundation.persistence import (
    Database,
    DatabaseRetryPolicy,
    DatabaseSettings,
    MigrationChecksumError,
    MigrationRunner,
    Repository,
    TenantIsolationError,
)

pytestmark = [pytest.mark.integration, pytest.mark.f3]

DEFAULT_DSN = "postgresql+asyncpg://mdr:mdr@localhost:5432/mdr"


@pytest.fixture
async def database() -> AsyncIterator[Database]:
    settings = DatabaseSettings(
        dsn=os.environ.get("POSTGRES_DSN", DEFAULT_DSN),
        pool_size=2,
        max_overflow=0,
        connect_timeout=2.0,
        command_timeout=15.0,
    )
    try:
        instance = await Database.connect(
            settings, retry_policy=DatabaseRetryPolicy(max_attempts=1)
        )
    except Exception as exc:  # noqa: BLE001 - any connection error means skip
        pytest.skip(f"PostgreSQL not available at {settings.dsn}: {exc}")

    try:
        yield instance
    finally:
        await instance.close()


@pytest.fixture
async def migrated(database: Database) -> MigrationRunner:
    runner = MigrationRunner(database)
    await runner.apply_pending()
    return runner


async def test_database_ping(database: Database) -> None:
    assert await database.ping() is True


async def test_migrations_validate_and_are_idempotent(
    database: Database, migrated: MigrationRunner
) -> None:
    assert migrated.validate()
    results = await migrated.apply_pending()
    assert [result.version for result in results] == [1]
    assert all(result.applied is False for result in results)


async def test_repository_round_trip_and_tenant_isolation(
    database: Database, migrated: MigrationRunner
) -> None:
    metadata = MetaData()
    async with database.engine.connect() as connection:
        await connection.run_sync(
            lambda sync_connection: metadata.reflect(
                bind=sync_connection, schema="mdr", only=["tenants"]
            )
        )
    tenants = metadata.tables["mdr.tenants"]

    tenant_a = f"tenant-a-{uuid4()}"
    tenant_b = f"tenant-b-{uuid4()}"

    async with database.session() as session:
        transaction = await session.begin()
        try:
            repo_a = Repository(session, tenant_id=tenant_a)
            repo_b = Repository(session, tenant_id=tenant_b)

            await repo_a.insert(
                tenants, {"tenant_id": tenant_a, "name": "Tenant A", "status": "active"}
            )
            await repo_b.insert(
                tenants, {"tenant_id": tenant_b, "name": "Tenant B", "status": "active"}
            )

            rows_a = await repo_a.fetch_all(repo_a.scoped_select(tenants))
            rows_b = await repo_b.fetch_all(repo_b.scoped_select(tenants))
            assert [row.tenant_id for row in rows_a] == [tenant_a]
            assert [row.tenant_id for row in rows_b] == [tenant_b]

            with pytest.raises(TenantIsolationError):
                await repo_a.fetch_all(select(tenants))

            with pytest.raises(TenantIsolationError):
                await repo_a.insert(
                    tenants,
                    {"tenant_id": tenant_b, "name": "Cross", "status": "active"},
                )

            updated = await repo_a.update(
                tenants, {"name": "Tenant A2"}, where=tenants.c.tenant_id == tenant_a
            )
            assert updated == 1

            cross_update = await repo_a.update(
                tenants, {"name": "Cross"}, where=tenants.c.tenant_id == tenant_b
            )
            assert cross_update == 0

            deleted = await repo_a.delete(tenants, where=tenants.c.tenant_id == tenant_a)
            assert deleted == 1
        finally:
            await transaction.rollback()


async def test_applied_migration_checksum_drift_is_rejected(
    database: Database, migrated: MigrationRunner
) -> None:
    original = migrated.discover()[0].checksum
    try:
        async with database.engine.begin() as connection:
            await connection.execute(
                text("UPDATE public.schema_migrations SET checksum = 'deadbeef' WHERE version = 1")
            )
        with pytest.raises(MigrationChecksumError):
            await migrated.apply_pending()
    finally:
        async with database.engine.begin() as connection:
            await connection.execute(
                text("UPDATE public.schema_migrations SET checksum = :checksum WHERE version = 1"),
                {"checksum": original},
            )
