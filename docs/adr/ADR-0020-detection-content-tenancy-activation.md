# ADR-0020: Detection Content Tenancy and Activation

Status: APPROVED - ALL PHASES
Date: 2026-11-18
Gate 2 Approval: 2026-11-18
Related Requirements: API-004, API-008, DAT-007
Related Architecture: `docs/architecture/MDR_Console_API_Architecture.md`,
`docs/architecture/MDR_Detection_Architecture.md`,
`docs/architecture/MDR_End_to_End_Architecture.md`

## Context

Detection content (event/pattern/correlation templates and maps) is shared
platform IP but must be safely tunable per tenant. A tenant must not alter
platform-wide content or affect other tenants.

## Options Considered

1. **Dual scope (`platform`/`tenant`) with a per-tenant active-version pointer.**
   Bounded blast radius and explicit activation.
2. **Platform-only content.** Rejected: no tenant tuning.
3. **Per-tenant full copies.** Rejected: drift and unbounded maintenance.

## Decision

- Detection content carries a `scope` of `platform` or `tenant`.
- Each tenant has an `active_version` pointer; absent a tenant override it
  resolves to the platform default version.
- Platform-scope edits are restricted to platform admins; tenant admins may
  create and activate tenant-scope content only.
- Validation, activation and rollback are versioned and audited.

## Trade-offs

- Adds a resolution step at evaluation time, but keeps tenant changes isolated.
- Platform-wide rollouts remain simple because most tenants follow the default
  pointer.

## Consequences

- `@mdr-contract` defines content scope, activation and rollback DTOs.
- Detection evaluation records the resolved content version on each finding.
