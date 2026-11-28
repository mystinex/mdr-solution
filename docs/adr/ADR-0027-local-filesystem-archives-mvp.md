# ADR-0027: Local Filesystem Archives and Logs for MVP

Status: APPROVED - ALL PHASES
Date: 2026-11-18
Gate 2 Approval: 2026-11-18
Related Requirements: DAT-002, DAT-005, AVL-002
Related Architecture: `docs/architecture/MDR_Data_Lifecycle_Architecture.md`,
`docs/architecture/MDR_Backend_Gateway_Architecture.md`,
`docs/architecture/MDR_End_to_End_Architecture.md`

## Context

The MVP runs on a single host. Bronze/Silver payloads, archived Gold/detection/
incident/audit records and backups need durable storage that is encrypted,
integrity-verifiable and restorable. Object storage adds infrastructure and cost
for the MVP.

## Options Considered

1. **S3-compatible object storage.** Durable and scalable, but adds an external
   dependency and cost for a single-host MVP.
2. **Local filesystem with an adapter.** Simple, no external dependency; requires
   disk budgeting, retention, encryption and backup discipline.
3. **Database-only storage.** Avoids a separate store but bloats PostgreSQL and
   complicates retention for large payloads.

## Decision

Adopt option 2 for the MVP.

- Archives and backups may reside on the local filesystem behind an archive
  adapter.
- Archives are encrypted at rest and integrity-verified on restore.
- Local archive storage is bounded by configured disk budgets and retention
  limits; silent discard is prohibited.
- Restore is tested before MVP acceptance.
- Backup destination is a separate volume or off-host location; the MVP target is
  RPO 1 hour / RTO 4 hours (`AVL-002`).
- Archive encryption keys are protected by the OS keystore (DPAPI/CNG) in the
  MVP; managed KMS is Phase 2+.
- A disk-budget alert and a scheduled retention job prevent unbounded growth.
- Container logs remain structured JSON on stdout for scraping; local file logs
  apply only where already specified (agent).
- Phase 2+ moves archives to cloud object storage behind the same adapter.

## Trade-offs

- Local disk is a single point of failure until backups are externalized; backup
  destination and RPO/RTO must be documented.
- Disk growth requires retention enforcement and monitoring.
- The adapter seam keeps the Phase 2+ migration non-breaking.

## Security and Failure Impact

- Encryption at rest and role-restricted access protect archived telemetry.
- Disk exhaustion degrades archiving; alerts and retention enforcement mitigate
  it.
- Restore integrity checks prevent silently corrupted archives.

## Migration Path

The archive adapter allows replacing local filesystem storage with object
storage without changing callers or contracts.
