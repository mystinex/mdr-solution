# ADR-0022: Correlation State Durability

Status: APPROVED - ALL PHASES
Date: 2026-11-18
Gate 2 Approval: 2026-11-18
Related Requirements: COR-001, COR-003, COR-004
Related Architecture: `docs/architecture/MDR_Correlation_Architecture.md`,
`docs/architecture/MDR_Detection_Architecture.md`,
`docs/architecture/MDR_End_to_End_Architecture.md`

## Context

Correlation is stateful: windows, sequences and thresholds live across multiple
events. A crash or restart must not silently lose active windows or emit
duplicate findings.

## Options Considered

1. **Redis AOF for active windows plus PostgreSQL persistence of completed
   results before publication.** Bounded state in Redis, durable outcomes in the
   system of record.
2. **Redis-only state without AOF.** Rejected: active windows lost on restart.
3. **PostgreSQL for every state mutation.** Rejected: too costly at event rate.

## Decision

- Keep active correlation state in Redis with **AOF enabled**.
- Persist **completed results** to PostgreSQL before publishing them; completion
  is idempotent and yields exactly-one result per correlation instance.
- Expire stale windows with an audit record; replay is idempotent.
- MVP recovery target: RPO 15 min / RTO 30 min for correlation/incident state.

## Trade-offs

- Dual storage adds write paths, but keeps hot state fast and outcomes durable.
- On restart, active windows may be replayed rather than perfectly restored;
  duplicate suppression via `event_id`/correlation instance id prevents
  double findings.

## Consequences

- `@mdr-contract` defines correlation instance identity and completion records.
- Integration tests cover crash/restart, out-of-order events and expiry.
