"""Unit tests for tenant context derived from verified claims."""

from __future__ import annotations

import pytest

from mdr_foundation.security.context import (
    TenantContext,
    TenantContextError,
    bind_tenant_context,
    current_tenant_id,
    require_tenant_id,
    reset_tenant_context,
)


def test_from_claims_extracts_identity_roles_and_scopes() -> None:
    context = TenantContext.from_claims(
        {
            "tenant_id": "tenant-a",
            "sub": "user-1",
            "roles": ["analyst", "admin"],
            "scope": "incidents:read notifications:read",
            "trace_id": "trace-1",
            "session_epoch": 4,
        }
    )
    assert context.tenant_id == "tenant-a"
    assert context.user_id == "user-1"
    assert context.roles == ("analyst", "admin")
    assert context.scopes == ("incidents:read", "notifications:read")
    assert context.trace_id == "trace-1"
    assert context.session_epoch == 4
    assert context.has_role("analyst") is True
    assert context.has_scope("incidents:read") is True


def test_missing_tenant_claim_is_rejected() -> None:
    with pytest.raises(TenantContextError):
        TenantContext.from_claims({"sub": "user-1"})


def test_contextvar_binding_and_required_tenant() -> None:
    context = TenantContext.from_claims({"tenant_id": "tenant-a"})
    token = bind_tenant_context(context)
    try:
        assert current_tenant_id() == "tenant-a"
        assert require_tenant_id() == "tenant-a"
    finally:
        reset_tenant_context(token)

    assert current_tenant_id() is None
    with pytest.raises(TenantContextError):
        require_tenant_id()
