# ADR-0019: Rate Limiting and Tenant Quotas

Status: APPROVED - ALL PHASES
Date: 2026-11-18
Gate 2 Approval: 2026-11-18
Related Requirements: API-007, API-009
Related Architecture: `docs/architecture/MDR_Console_API_Architecture.md`,
`docs/architecture/MDR_End_to_End_Architecture.md`

## Context

A single noisy tenant or client must not starve others on the shared MVP host.
The platform needs fair, observable limits without a dedicated gateway product.

## Options Considered

1. **Layered Redis sliding-window limits (per user, then per tenant).** Fair,
   tenant-isolated, and simple to operate with the existing Redis.
2. **Fixed-window counters.** Cheaper but allows burst spikes at window edges.
3. **No limits.** Rejected: one client can exhaust shared resources.

## Decision

- Enforce layered **Redis sliding-window** limits: per-user first, then
  per-tenant, with configurable defaults (600/min per user, 6000/min per tenant
  in the MVP).
- Return `429 Too Many Requests` with `Retry-After` and `X-RateLimit-*`
  headers.
- Limits are configuration-driven and audited when changed.

## Trade-offs

- Sliding windows cost more Redis operations than fixed windows, acceptable at
  MVP scale.
- Limits are per-instance aware via shared Redis, so they remain correct as the
  API scales horizontally.

## Consequences

- `@mdr-contract` defines rate-limit headers and the 429 error shape.
- Alerts fire when a tenant approaches its quota.
