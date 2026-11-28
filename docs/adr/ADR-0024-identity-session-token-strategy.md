# ADR-0024: Identity, Session and Token Strategy

Status: APPROVED - ALL PHASES
Date: 2026-11-18
Gate 2 Approval: 2026-11-18
Related Requirements: IAM-001, IAM-002, IAM-003, IAM-004, IAM-005, IAM-006,
  IAM-007, IAM-008
Related Architecture: `docs/architecture/MDR_IAM_Tenancy_Architecture.md`,
`docs/architecture/MDR_Console_API_Architecture.md`,
`docs/architecture/MDR_End_to_End_Architecture.md`

## Context

The MVP must authenticate analysts, admins and agents without an external IdP,
while supporting MFA, revocation and future federation.

## Options Considered

1. **Self-hosted JWT access tokens + refresh sessions, argon2id hashes, TOTP MFA,
   Redis session epoch revocation.** Meets MVP needs and leaves an SSO seam.
2. **External IdP from day one.** Deferred: adds cost/complexity for the MVP.
3. **Opaque server-side sessions only.** Viable but complicates stateless API
   scaling and WebSocket auth.

## Decision

- Users authenticate with argon2id password hashes and optional TOTP MFA.
- Issue short-lived JWT **access tokens** plus refresh sessions; enforce
  revocation via a Redis/DB **session epoch**.
- Authorization is deny-by-default RBAC with canonical roles and explicit
  `scopes` for platform admins.
- Agents enroll with a tenant enrollment token, then use signed per-agent bearer
  tokens (`ADR-0010`); secrets are encrypted at rest.
- External IdP/SSO/SCIM is a Phase 2+ seam behind the same token/claim contract.

## Trade-offs

- Self-hosted auth shifts security burden to the platform, mitigated by standard
  primitives, MFA and audit.
- JWTs are not instantly revocable; the epoch check closes that gap at the cost
  of a lookup.

## Consequences

- `@mdr-contract` defines the JWT claim set, roles/scopes, enrollment and
  revocation contracts.
- Identity events (login, MFA, delegation, enrollment, revocation) are audited.
