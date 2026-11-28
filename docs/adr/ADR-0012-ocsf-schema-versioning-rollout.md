# ADR-0012: OCSF Schema Versioning, Rollout and Reprocessing

Status: APPROVED - ALL PHASES
Date: 2026-11-18
Gate 2 Approval: 2026-11-18
Related Requirements: NRM-003, NRM-007, NRM-009, NRM-004, DAT-001
Related Architecture: `docs/architecture/MDR_Normalization_Architecture.md`

## Context

Normalization is pinned to an OCSF version and a set of mapping versions
(`NRM-009`). OCSF evolves, and mapping bugs are discovered; the platform must
upgrade or correct mappings without losing evidence, creating duplicate
detections, or leaving events stuck. Every normalized event must record the
schema and mapping version used, and raw events must be reprocessable
(`NRM-007`).

## Options Considered

1. **Big-bang in-place upgrade.** Switch the active version and normalize only
   new events; old events keep their version. Simple but leaves mixed versions
   and no correction path for past mappings.
2. **Automated continuous reprocessing.** Reprocess all archived events on every
   change. Accurate but expensive and risks duplicate detections and load
   spikes.
3. **Versioned controlled rollout with admin-triggered reprocessing.** Validate
   compatibility, activate per environment, support rollback, and reprocess
   archived events on audited request.

## Decision

Adopt option 3.

- The active OCSF and mapping versions are explicit configuration and are
  recorded on every Gold event.
- A new version must pass mapping/validation compatibility checks before
  activation.
- Rollback to the previous approved version is supported when activation causes
  validation or mapping failures.
- Reprocessing reads archived Silver/Bronze, reuses the same `event_id`, and
  records a new mapping/version outcome; idempotency prevents duplicate
  detections.
- Reprocessing is admin-triggered, scoped (tenant/time range), and audited.

## Trade-offs

- Mixed versions exist between activation and reprocessing; consumers must read
  the recorded version.
- Reprocessing adds compute/IO cost; scoped, audited runs bound the impact.
- Small additional storage for version/provenance metadata.

## Security and Failure Impact

- Immutable raw/Silver archive guarantees evidence is not lost.
- Idempotency keys and `(tenant_id, event_id, stage)` uniqueness prevent
  duplicate Gold events and detections.
- Rollback restores service if a version is defective.
- Reprocessing runs are tenant-scoped and audited.

## Migration Path

The version manager and mapper registry are interfaces; future OCSF versions and
OS families are added as new mapper plugins with the same rollout, rollback and
reprocessing controls.
