"""Unit tests for the tenant-safe repository guard."""

from __future__ import annotations

from typing import cast

import pytest
from sqlalchemy import Column, MetaData, String, Table, select
from sqlalchemy.ext.asyncio import AsyncSession

from mdr_foundation.persistence import (
    Repository,
    TenantIsolationError,
    apply_tenant_scope,
)
from mdr_foundation.persistence.repository import statement_is_tenant_scoped


def _table() -> Table:
    metadata = MetaData()
    return Table(
        "widgets",
        metadata,
        Column("tenant_id", String, primary_key=True),
        Column("widget_id", String, primary_key=True),
        Column("name", String, nullable=False),
    )


def test_apply_tenant_scope_injects_and_rejectsmismatch() -> None:
    assert apply_tenant_scope({"name": "a"}, "tenant-a") == {
        "tenant_id": "tenant-a",
        "name": "a",
    }
    assert apply_tenant_scope({"tenant_id": "tenant-a"}, "tenant-a")["tenant_id"] == "tenant-a"

    with pytest.raises(TenantIsolationError):
        apply_tenant_scope({"tenant_id": "tenant-b"}, "tenant-a")


def test_statement_guards_accept_only_tenant_scoped_queries() -> None:
    table = _table()
    scoped = select(table).where(table.c.tenant_id == "tenant-a")
    unscoped = select(table).where(table.c.name == "a")

    assert statement_is_tenant_scoped(scoped) is True
    assert statement_is_tenant_scoped(unscoped) is False


def test_repository_requires_tenant_context() -> None:
    session = cast(AsyncSession, None)
    with pytest.raises(TenantIsolationError):
        Repository(session, tenant_id="")
    with pytest.raises(TenantIsolationError):
        Repository(session).require_tenant()


def test_repository_scoped_select_and_guard() -> None:
    session = cast(AsyncSession, None)
    repository = Repository(session, tenant_id="tenant-a")
    table = _table()

    scoped = repository.scoped_select(table)
    assert repository.ensure_scoped(scoped) is scoped
    assert statement_is_tenant_scoped(scoped) is True

    with pytest.raises(TenantIsolationError):
        repository.ensure_scoped(select(table).where(table.c.name == "a"))
