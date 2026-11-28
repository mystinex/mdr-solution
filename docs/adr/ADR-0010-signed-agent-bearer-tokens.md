# ADR-0010: Signed Per-Agent Bearer Tokens for MVP Agent Authentication

Status: APPROVED - ALL PHASES
Date: 2026-11-18
Gate 2 Approval: 2026-11-18
Related Requirements: BKD-001, BKD-002, BKD-009, AGT-006, AGT-007, IAM-002
Related Architecture: `docs/architecture/MDR_Backend_Gateway_Architecture.md`

## Context

The backend must authenticate agent connections, bind credentials to a tenant
and device, support revocation and renewal, and prevent one agent's credentials
from authenticating another (`BKD-002`, `BKD-009`). The MVP runs on a single host
with 100 endpoints and needs a low-operational-overhead identity model.

## Options Considered

1. **mTLS for every agent.** Strong mutual authentication, but adds certificate
   issuance, rotation, distribution and proxy complexity for the MVP.
2. **Signed per-agent bearer tokens.** Backend-generated, agent-specific,
   short-lived tokens refreshed via the authenticated channel; simple to
   rotate and revoke.
3. **Shared tenant API key.** Simple but violates per-agent identity and
   revocation isolation.

## Decision

Adopt option 2 for the MVP: **signed per-agent bearer tokens**.

- The backend issues agent-specific credentials at registration, bound to
  `tenant_id` and `device_uid`.
- Tokens are validated on every WSS connection and renewal; revoked credentials
  are rejected immediately.
- Tokens are stored agent-side in the encrypted credential store.
- mTLS is the Phase 2+ target for higher-assurance deployments.

## Trade-offs

- Bearer tokens require secure storage and rotation; mitigated by the encrypted
  store and overlap-window renewal.
- Without client certificates, mutual assurance is weaker than mTLS; acceptable
  for the MVP threat model and compensated by short lifetimes and revocation.

## Security and Failure Impact

- Per-agent binding prevents cross-agent and cross-tenant credential reuse.
- Revocation is enforced at the gateway before any processing.
- Tokens never appear in logs or URLs.

## Migration Path

Introduce mTLS at the gateway alongside bearer tokens in Phase 2+, then retire
bearer tokens once certificate lifecycle management is proven.
