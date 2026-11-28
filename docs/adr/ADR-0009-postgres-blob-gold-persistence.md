# ADR-0009: PostgreSQL + Blob Archive for Gold Persistence

Status: APPROVED - ALL PHASES
Date: 2026-11-18
Gate 2 Approval: 2026-11-18
Related Requirements: NRM-001, NRM-007, NRM-011, DAT-001..DAT-010,
MDR-012
Related Architecture: `docs/architecture/MDR_End_to_End_Architecture.md`

## Context

The platform needs a durable system of record for Gold OCSF events, findings,
incidents, configs and audit, plus archival of Bronze/Silver payloads for
forensics and reprocessing. Gold OCSF attributes are flexible, while query and
correlation keys must be fast and indexed. Multi-tenant isolation is mandatory.

## Options Considered

1. **Document database for Gold events.** Flexible schema but a second database
   technology to operate, secure and back up alongside relational config/incident
   data.
2. **PostgreSQL with `JSONB` + typed indexed columns, plus a blob/object archive
   for raw/Silver payloads.** One relational SoR, flexible attributes and fast
   indexed keys.
3. **Store full payloads inline in PostgreSQL only.** Simple but bloats the SoR
   and hurts performance and retention management.

## Decision

Adopt option 2.

- **PostgreSQL:** Gold events/summaries, `DetectionFinding`, incidents,
  investigation timelines, template/map configs and immutable audit logs.
  `JSONB` for flexible OCSF/risk attributes; typed indexed columns for
  `tenant_id`, `os_type`, `event_id`, `device_uid`, `class_uid`, `event_time`,
  `status`, `severity`.
- **Blob/object archive:** Bronze/Silver payloads referenced by
  `raw_ref`/`provenance_ref`, enabling OCSF reprocessing and forensics.
- **Multi-tenancy:** `tenant_id NOT NULL` leads composite keys/indexes;
  parameterized queries; forward-only migrations; immutable tables never
  `UPDATE`d/`DELETE`d.
- **Redis** remains ephemeral only.

## Trade-offs

- `JSONB` queries can be slower than fully normalized columns; mitigated by
  generated/indexed keys for hot fields.
- A blob store adds a component, but keeps the SoR lean and retention separable.

## Security and Failure Impact

- Tenant-scoped composite keys and parameterized queries prevent cross-tenant
  access and injection.
- Immutable audit and OCSF event rows preserve evidence integrity.
- Blob references preserve raw evidence even if normalization changes.

## Migration Path

The relational schema is versioned via migrations. A dedicated document/search
store can be added later as a read optimization without changing the SoR
contract.
