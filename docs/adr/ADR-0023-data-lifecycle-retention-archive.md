# ADR-0023: Data Lifecycle Retention and Archive Policy

Status: APPROVED - ALL PHASES
Date: 2026-11-18
Gate 2 Approval: 2026-11-18
Related Requirements: DAT-001, DAT-002, DAT-003, DAT-005, DAT-006
Related Architecture: `docs/architecture/MDR_Data_Lifecycle_Architecture.md`,
`docs/architecture/MDR_End_to_End_Architecture.md`

## Context

Bronze, Silver and Gold data have different value, cost and privacy profiles.
Retention must be enforceable, auditable, and reversible where legal hold
applies, within a small MVP budget.

## Options Considered

1. **Per-layer retention with partition-drop deletion and archive-before-delete.**
   Efficient and auditable.
2. **Uniform retention for all layers.** Rejected: over-retains raw telemetry and
   violates minimization.
3. **Delete-only without archive.** Rejected: loses audit/reprocessing ability.

## Decision

- Apply per-layer retention defaults (raw/Silver 7 days, Gold 30 days,
  detections/incidents 180 days, audit 365 days archived, ops telemetry 30
  days), configurable within approved bounds.
- Enforce deletion by dropping time-range partitions; archive before delete for
  layers requiring traceability.
- Legal hold overrides retention and deletion and is audited.
- Archive and backups are encrypted; restore is tested before MVP acceptance
  (RPO 1 h / RTO 4 h).

## Trade-offs

- Partition-drop deletion is fast but requires consistent partition management.
- Archiving adds storage cost, offset by cheaper cold tiers and bounded
  retention.

## Consequences

- `@mdr-contract` defines retention/classification metadata and export shapes.
- Lifecycle jobs emit audit records for retention changes, holds and deletions.
