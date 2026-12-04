"""Tenant-safe repository base with an explicit scoping guard.

The guard rejects any SELECT that does not reference a ``tenant_id`` column in
its WHERE clause. Inserts inject/validate ``tenant_id``; updates/deletes always
add the tenant filter themselves. This is application-level isolation for the
MVP (ADR-0011); PostgreSQL RLS is a Phase 2+ defense-in-depth layer.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from sqlalchemy import ColumnElement, Select, Table, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import visitors

from mdr_foundation.persistence.errors import TenantIsolationError


def _is_tenant_column(element: object) -> bool:
    return (
        getattr(element, "name", None) == "tenant_id"
        and getattr(element, "table", None) is not None
    )


def statement_is_tenant_scoped(statement: Select[Any]) -> bool:
    """Return ``True`` when the statement's WHERE clause filters ``tenant_id``."""

    where_clause = statement.whereclause
    if where_clause is None:
        return False
    return any(_is_tenant_column(element) for element in visitors.iterate(where_clause))


def apply_tenant_scope(values: Mapping[str, Any], tenant_id: str) -> dict[str, Any]:
    """Inject ``tenant_id`` into insert values and reject cross-tenant writes."""

    scoped = dict(values)
    existing = scoped.get("tenant_id")
    if existing is not None and existing != tenant_id:
        raise TenantIsolationError(
            f"insert tenant_id {existing!r} does not match repository tenant {tenant_id!r}"
        )
    scoped["tenant_id"] = tenant_id
    return scoped


class Repository:
    """Base repository bound to one tenant and one AsyncSession."""

    def __init__(self, session: AsyncSession, *, tenant_id: str | None = None) -> None:
        if tenant_id is not None and not tenant_id:
            raise TenantIsolationError("tenant_id must be non-empty when provided")
        self._session = session
        self._tenant_id = tenant_id

    @property
    def session(self) -> AsyncSession:
        return self._session

    @property
    def tenant_id(self) -> str | None:
        return self._tenant_id

    def require_tenant(self) -> str:
        if not self._tenant_id:
            raise TenantIsolationError("repository has no tenant context")
        return self._tenant_id

    def scoped_select(self, table: Table) -> Select[Any]:
        """Build a SELECT pre-filtered to this repository's tenant."""

        return select(table).where(table.c.tenant_id == self.require_tenant())

    def ensure_scoped(self, statement: Select[Any]) -> Select[Any]:
        """Reject a SELECT that is not explicitly tenant-scoped."""

        if not statement_is_tenant_scoped(statement):
            raise TenantIsolationError("query rejected: WHERE must reference tenant_id (ADR-0011)")
        return statement

    async def fetch_all(self, statement: Select[Any]) -> list[Any]:
        self.ensure_scoped(statement)
        result = await self._session.execute(statement)
        return list(result.all())

    async def fetch_one(self, statement: Select[Any]) -> Any | None:
        self.ensure_scoped(statement)
        result = await self._session.execute(statement)
        return result.first()

    async def insert(self, table: Table, values: Mapping[str, Any]) -> None:
        scoped = apply_tenant_scope(values, self.require_tenant())
        await self._session.execute(table.insert().values(**scoped))

    async def update(
        self,
        table: Table,
        values: Mapping[str, Any],
        *,
        where: ColumnElement[bool],
    ) -> int:
        tenant = self.require_tenant()
        if "tenant_id" in values and values["tenant_id"] != tenant:
            raise TenantIsolationError("cannot change tenant_id through repository update")
        statement = (
            table.update().where(table.c.tenant_id == tenant).where(where).values(dict(values))
        )
        result = await self._session.execute(statement)
        return int(getattr(result, "rowcount", 0) or 0)

    async def delete(self, table: Table, *, where: ColumnElement[bool]) -> int:
        tenant = self.require_tenant()
        statement = table.delete().where(table.c.tenant_id == tenant).where(where)
        result = await self._session.execute(statement)
        return int(getattr(result, "rowcount", 0) or 0)
