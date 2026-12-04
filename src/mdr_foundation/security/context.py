"""Tenant context derived from verified claims, propagated via contextvars."""

from __future__ import annotations

from collections.abc import Mapping
from contextvars import ContextVar, Token
from dataclasses import dataclass
from typing import Any


class TenantContextError(Exception):
    """Raised when tenant context is missing or malformed."""


def _string_tuple(value: Any, field: str) -> tuple[str, ...]:
    if value is None:
        return ()
    if isinstance(value, str):
        return (value,) if value else ()
    if isinstance(value, (list, tuple)):
        return tuple(str(item) for item in value)
    raise TenantContextError(f"{field} must be a string or a list of strings")


@dataclass(frozen=True, slots=True)
class TenantContext:
    """Tenant/user identity from already-verified claims (never raw tokens)."""

    tenant_id: str
    user_id: str | None = None
    roles: tuple[str, ...] = ()
    scopes: tuple[str, ...] = ()
    trace_id: str | None = None
    session_epoch: int | None = None

    @classmethod
    def from_claims(cls, claims: Mapping[str, Any]) -> TenantContext:
        tenant = claims.get("tenant_id")
        if not isinstance(tenant, str) or not tenant.strip():
            raise TenantContextError("verified claims must include a non-empty tenant_id")

        raw_user = claims.get("sub") or claims.get("user_id")
        user_id = str(raw_user) if isinstance(raw_user, (str, int)) and str(raw_user) else None

        roles = _string_tuple(claims.get("roles"), "roles")
        scopes = _string_tuple(claims.get("scopes"), "scopes")
        scope = claims.get("scope")
        if isinstance(scope, str) and scope.strip():
            scopes = tuple(scope.split())

        raw_epoch = claims.get("session_epoch")
        session_epoch = raw_epoch if isinstance(raw_epoch, int) else None

        raw_trace = claims.get("trace_id")
        trace_id = str(raw_trace) if isinstance(raw_trace, str) and raw_trace else None

        return cls(
            tenant_id=tenant,
            user_id=user_id,
            roles=roles,
            scopes=scopes,
            trace_id=trace_id,
            session_epoch=session_epoch,
        )

    def has_role(self, role: str) -> bool:
        return role in self.roles

    def has_scope(self, scope: str) -> bool:
        return scope in self.scopes


_CURRENT_TENANT: ContextVar[TenantContext | None] = ContextVar("mdr_tenant_context", default=None)


def bind_tenant_context(context: TenantContext) -> Token[TenantContext | None]:
    return _CURRENT_TENANT.set(context)


def reset_tenant_context(token: Token[TenantContext | None]) -> None:
    _CURRENT_TENANT.reset(token)


def current_tenant() -> TenantContext | None:
    return _CURRENT_TENANT.get()


def current_tenant_id() -> str | None:
    context = current_tenant()
    return context.tenant_id if context is not None else None


def require_tenant_id() -> str:
    context = current_tenant()
    if context is None:
        raise TenantContextError("no tenant context is bound")
    return context.tenant_id
