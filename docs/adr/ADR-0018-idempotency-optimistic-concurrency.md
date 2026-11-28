# ADR-0018: Idempotency and Optimistic Concurrency for Mutating APIs

Status: APPROVED - ALL PHASES
Date: 2026-11-18
Gate 2 Approval: 2026-11-18
Related Requirements: API-002, API-003, API-006
Related Architecture: `docs/architecture/MDR_Console_API_Architecture.md`,
`docs/architecture/MDR_End_to_End_Architecture.md`

## Context

Clients retry on timeouts, and multiple analysts can update the same incident
concurrently. The platform must avoid duplicate side effects while preventing
silent lost updates.

## Options Considered

1. **Client-generated idempotency keys plus row versions.** Explicit, testable,
   and works across retries.
2. **Server-side deduplication only.** Rejected: cannot distinguish an intended
   repeat action from a retry.
3. **Last-write-wins without versions.** Rejected: silent overwrite of analyst
   work.

## Decision

- Mutating endpoints accept an `Idempotency-Key`; the server records it with
  Redis `SET NX EX` (24 h TTL) and a PostgreSQL unique constraint as a durable
  backstop, returning the original response on replay.
- Incidents carry a monotonic `version`; mutations require
  `expected_version` (or `If-Match`) and return `409 Conflict` on mismatch.
- Idempotency and concurrency checks are enforced before any side effect.

## Trade-offs

- Requires clients to send keys and versions, but makes retries and concurrent
  edits deterministic.
- The 24 h idempotency window is a pragmatic MVP bound; long-running replays are
  rejected and audited.

## Consequences

- `@mdr-contract` defines the key/version headers and conflict error envelope.
- Integration tests cover duplicate submits, stale versions and cross-tenant
  keys.
