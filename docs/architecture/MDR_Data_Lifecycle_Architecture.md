# MDR Data Lifecycle Architecture (Classify -> Retain -> Redact -> Archive/Delete -> Export/Offboard)

Version: 1.0
Status: APPROVED - ALL PHASES
Gate 2 Approval: 2026-11-18
Scope: Phase 1 Windows MVP data lifecycle, with Phase 2+ residency and scale-out seams.
Gate 1 Reference: `docs/requirements/components/DAT_Data_Lifecycle_Requirements.md`
(`DAT-001` to `DAT-007`), approved `APPROVED - ALL PHASES` on 2026-11-18; related
`NRM-001`, `NRM-007`, `INC-002`, `AUD-001`, `AUD-002`, `AVL-002`, `REL-006`.
Related: `docs/architecture/MDR_End_to_End_Architecture.md`,
`docs/architecture/MDR_Normalization_Architecture.md`,
`docs/architecture/MDR_Detection_Architecture.md`,
`docs/architecture/MDR_Correlation_Architecture.md`,
`docs/architecture/MDR_Backend_Gateway_Architecture.md`,
`docs/adr/ADR-0009`, `ADR-0011`, `ADR-0012`.

## 1. Purpose and Audience

This document defines how the platform classifies, retains, redacts, archives,
deletes, exports and offboards telemetry and security data. It fixes the
lifecycle boundaries, retention enforcement mechanisms, archive-versus-delete
policy, legal-hold handling, tenant export/offboarding and privacy redaction
seams. Concrete policies, export formats and schemas are owned by
`@mdr-contract` and tenant configuration.

Audience: `@mdr-architect`, `@mdr-contract`, `@backend-engineer`,
`@frontend-engineer`, `@rag-*`, `@unit-test-engineer`,
`@integration-test-engineer`, `@cicd-engineer`.

## 2. Holistic Scope and Phased Boundaries

### 2.1 Phase 1 (Windows MVP)

- Classify every stored data class and enforce role-restricted, tenant-scoped
  access per class (`DAT-001`).
- Enforce configurable per-layer retention with automatic expiry, tenant-admin
  overrides within approved bounds, and audited retention changes (`DAT-002`).
- Redact sensitive values at the view layer for console, exports, operational
  telemetry and AI prompts, preserving evidence traceability (`DAT-004`).
- Archive expired Gold/detections/incidents/audit to encrypted cold storage;
  delete raw and Silver outright at retention (`DAT-002`).
- Support legal hold that overrides retention and deletion (`DAT-002` AC5,
  `DAT-003` AC6).
- Export tenant data on request and delete tenant data across all stores within
  30 days on offboarding, with backups expired within 90 days and deletion
  confirmed/audited (`DAT-003`).
- Keep audit records append-only, tamper-evident and separately retained
  (`DAT-007`).
- Encrypt archives/backups at rest, verify integrity on restore, and test
  restore before MVP acceptance (`DAT-005`).

### 2.2 Phase 2+ (Future)

- Data-subject request process (`DAT-004` production scope).
- Data residency and portability: tenant assigned to an approved region, no
  cross-region replication without authorization, portable export, residency
  evidence for auditors (`DAT-006`).
- Cross-region backup/archive, WORM audit storage and managed lifecycle policies
  at scale.
- Dedicated archive tier and lifecycle transitions under Kafka-scale retention.

### 2.3 Seams Preserved

- `tenant_region` metadata and region-aware storage adapters designed now;
  single-region in the MVP.
- Retention, archive, export and redaction behind adapters so stores can evolve.
- Per-layer retention is policy configuration, not application logic.
- Data classes are stable identifiers independent of storage engine.

## 3. System Context and External Boundaries

```mermaid
flowchart LR
  subgraph Stores["Data Stores"]
    PG[("PostgreSQL<br/>Gold, findings, incidents,<br/>configs, audit")]
    RED[("Redis<br/>ephemeral, TTL")]
    BLOB[("Blob archive<br/>Bronze/Silver")]
    COLD[("Cold archive<br/>encrypted")]
    VEC[("pgvector<br/>RAG embeddings")]
  end
  subgraph Lifecycle["Lifecycle Services"]
    CLS["Classification /<br/>Sensitivity Registry"]
    RET["Retention Enforcer<br/>(scheduled)"]
    HOLD["Legal Hold Registry"]
    ARCH["Archive / Backup<br/>Service"]
    EXP["Tenant Export<br/>Service"]
    OFF["Offboarding<br/>Orchestrator"]
    RED_S["Shared Redaction<br/>Service"]
    RVL["Retention Action Log"]
  end
  ADM["Tenant Admin / API"]
  AUD["Immutable Audit Store"]
  AI["RAG / AI Enrichment"]
  CON["Analyst Console"]

  ADM -->|"retention, export, offboard, hold"| RET
  ADM --> EXP
  ADM --> OFF
  ADM --> HOLD
  CLS --> RET
  HOLD --> RET
  HOLD --> OFF
  RET -->|"archive / delete"| PG
  RET -->|"TTL / purge"| RED
  RET -->|"lifecycle"| BLOB
  RET -->|"write"| RVL
  RET -->|"archive"| ARCH
  ARCH --> COLD
  OFF -->|"delete all stores"| PG
  OFF --> RED
  OFF --> BLOB
  OFF --> VEC
  OFF --> COLD
  EXP -->|"read"| PG
  EXP --> BLOB
  EXP --> AUD
  RED_S --> CON
  RED_S --> EXP
  RED_S --> AI
  RED_S -->|"redact logs"| RED_S
```

External boundaries:

- **Data stores:** PostgreSQL (system of record), Redis (ephemeral/TTL only),
  blob archive (Bronze/Silver), cold archive (encrypted), pgvector embeddings.
- **Classification/sensitivity registry:** maps fields and data classes to
  handling and access rules.
- **Retention enforcer:** scheduled, per-layer/per-tenant jobs that archive or
  delete and record outcomes.
- **Legal hold registry:** records holds that exempt data from deletion.
- **Archive/backup service:** encrypted cold storage, integrity verification and
    restore testing. For the MVP, archives and backups may reside on the local
    filesystem (encrypted at rest, integrity-verifiable, bounded by configured
    disk budgets and retention); Phase 2+ moves to object storage behind the same
    adapter (`DAT-005`, `ADR-0027`).
- **Export service:** tenant-scoped portable export of incidents, findings,
  audit and configured telemetry classes.
- **Offboarding orchestrator:** idempotent, resumable cross-store deletion.
- **Shared redaction service:** view-layer redaction for console, exports,
  operational telemetry and AI prompts.
- **Tenant admin API:** retention configuration, export requests, offboarding
  triggers and legal-hold management.
- **Immutable audit store:** append-only, tamper-evident records with separate
  retention.

## 4. Data Classification Model

| Class | Examples | Sensitivity | Default retention | Primary store | Access |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Raw source telemetry (Bronze) | OS event payloads, provider, event id | High | 7 days | Blob archive | Role-restricted, tenant-scoped |
| Silver transport payloads | Agent-enriched JSON | High | 7 days | Blob archive | Role-restricted, tenant-scoped |
| Gold normalized events | Immutable OCSF events | High | 30 days | PostgreSQL (JSONB + typed) | Role-restricted, tenant-scoped |
| Detections / findings | `DetectionFinding` | High | 180 days | PostgreSQL | Role-restricted, tenant-scoped |
| Incidents | Consolidated incidents, timelines | High | 180 days | PostgreSQL | Role-restricted, tenant-scoped |
| Enrichment output | MITRE RAG observations, citations | Medium-High | Follows parent detection/incident | PostgreSQL | Role-restricted, tenant-scoped |
| Audit records | Admin/security actions, access | Critical (immutable) | 365 days | PostgreSQL append-only | Role-restricted, audited access |
| Operational telemetry | Logs, metrics, traces | Low-Medium | 30 days | Observability store | Ops/role-restricted |
| Credentials / secrets | Tokens, keys, agent secrets | Critical | Not in telemetry | Secret manager | Strictly service-scoped |

- Sensitive fields within telemetry (command lines, paths, registry values,
  scripts, usernames, hostnames) are tagged by the classification registry and
  redacted at the view layer (`DAT-001`, `DAT-004`).
- Secrets and credentials are never written into telemetry or archives
  (`DAT-001` AC4, `SEC-008`).
- Classification rules are documented, versioned and reviewable (`DAT-001` AC5).

## 5. Component Catalog and Boundaries

| Component | Responsibility | Must not own |
| :--- | :--- | :--- |
| Classification / Sensitivity Registry | Tag data classes and sensitive fields; drive handling and access rules. | Storage engines, retention jobs |
| Retention Enforcer | Apply per-layer/per-tenant retention; archive or delete; record outcomes; honor legal holds. | Detection, scoring, incident content |
| Legal Hold Registry | Record holds and scopes; exempt held data from retention and offboarding. | Data deletion itself |
| Archive / Backup Service | Encrypt, checksum and store cold archives; verify integrity; support tested restore. | Hot-path data serving |
| Tenant Export Service | Produce tenant-scoped portable export bundles with manifests. | Cross-tenant reads |
| Offboarding Orchestrator | Idempotently delete a tenant's data across all stores within 30 days; confirm and audit. | Normal request processing |
| Shared Redaction Service | Apply configurable view-layer redaction for console, exports, telemetry and AI prompts. | Owning raw data |
| Retention Action Log | Record what was retained, archived or deleted with policy version. | Security audit of admins |
| Audit Store | Append-only, hash-chained, tamper-evident security/admin records. | Operational telemetry |
| Region Adapter Seam | Carry `tenant_region` and select region-scoped storage. | Multi-region implementation in MVP |

Lifecycle services must never re-implement detection, scoring, incident building
or RAG; they operate on the data those stages produce.

## 6. High-Level Data Flows

### 6.1 Retention enforcement

```mermaid
sequenceDiagram
  participant SCH as Scheduler
  participant RET as Retention Enforcer
  participant HOLD as Legal Hold Registry
  participant PG as PostgreSQL
  participant ARCH as Archive Service
  participant BLOB as Blob Archive
  participant LOG as Retention Action Log

  SCH->>RET: run per layer and tenant
  RET->>HOLD: check holds for class/scope
  HOLD-->>RET: held record ids/scopes
  RET->>RET: compute eligible records (age > policy)
  alt archive class
    RET->>PG: export eligible rows
    RET->>ARCH: write encrypted archive + manifest
    ARCH-->>RET: checksum / archive ref
    RET->>PG: purge archived rows (partition drop where possible)
  else delete class
    RET->>PG: delete eligible rows (partition drop)
    RET->>BLOB: expire objects via lifecycle
  end
  RET->>LOG: record counts, action, policy version, archive refs
  RET-->>SCH: job result
```

- Jobs are idempotent, checkpointed and resumable; a partial failure never
  deletes without a recorded outcome.
- PostgreSQL deletion uses time-range partitions per layer for efficient bulk
  removal; archived rows are copied to cold storage before the partition or rows
  are purged.
- Redis relies on TTL and is never a system of record.
- Blob archive uses object lifecycle policies aligned to the retention table.

### 6.2 Legal hold

```mermaid
flowchart LR
  ADM["Tenant Admin"] -->|"create/update hold"| HOLD[("Legal Hold Registry")]
  HOLD -->|"scope + reason + status"| RET["Retention Enforcer"]
  HOLD -->|"scope + reason + status"| OFF["Offboarding Orchestrator"]
  RET -->|"skip held records"| LOG["Retention Action Log"]
  OFF -->|"block held deletions"| LOG
```

- A hold records `hold_id`, `tenant_id`, scope (tenant, incident, data class or
  specific record id), reason, creator, timestamps, review/expiry and status.
- Legal hold always overrides retention and offboarding deletion, and the
  override is recorded (`DAT-002` AC5, `DAT-003` AC6).
- Hold creation, change and release are immutable audit events.

### 6.3 Expiry: archive versus delete

| Class | At retention expiry | Rationale |
| :--- | :--- | :--- |
| Raw / Silver | Delete outright | Minimizes sensitive raw footprint |
| Gold events | Archive to cold storage, then purge hot | Reproduction/investigation and audit |
| Detections | Archive to cold storage | Audit obligation, incident history |
| Incidents | Archive to cold storage | Audit obligation, investigation |
| Enrichment | Follow parent detection/incident | Evidence cohesion |
| Audit | Archive to immutable cold storage | Audit retention (up to 2555 days) |
| Operational telemetry | Delete outright | Not a durable security record |

### 6.4 Export and offboarding

```mermaid
sequenceDiagram
  participant ADM as Tenant Admin
  participant EXP as Export Service
  participant OFF as Offboarding Orchestrator
  participant HOLD as Legal Hold Registry
  participant PG as PostgreSQL
  participant BLOB as Blob Archive
  participant VEC as pgvector
  participant COLD as Cold Archive
  participant AUD as Audit Store

  ADM->>EXP: request tenant export
  EXP->>PG: read incidents, findings, audit, configs
  EXP->>BLOB: read configured telemetry classes
  EXP->>EXP: build portable bundle + manifest + checksums
  EXP-->>ADM: export artefact

  ADM->>OFF: offboard tenant
  OFF->>HOLD: enumerate holds
  HOLD-->>OFF: held scopes
  OFF->>PG: delete non-held tenant data
  OFF->>BLOB: delete non-held payloads
  OFF->>VEC: delete tenant embeddings
  OFF->>COLD: schedule backup/archive expiry within 90 days
  OFF->>AUD: record deletion confirmation
  OFF-->>ADM: deletion report
```

- **Export:** tenant-scoped; covers incidents, findings, audit and configured
  telemetry classes; portable format with a manifest and checksums (`DAT-003`
  AC1/2, `DAT-006` AC3).
- **Offboarding:** idempotent and resumable; deletes across PostgreSQL, Redis,
  blob, pgvector and cold archive; tenant data gone within 30 days; backup
  copies expire within 90 days; deletion confirmed and audited; residual data is
  inaccessible to any other tenant (`DAT-003`).
- A deletion report records per-store counts and verification results.

### 6.5 View-layer redaction

```mermaid
flowchart LR
  PG[("Gold / findings / incidents")]
  RULES["Redaction Rules<br/>(configurable, audited)"]
  RS["Shared Redaction Service"]
  CON["Analyst Console"]
  EXP["Export"]
  OPS["Operational Telemetry"]
  AI["AI / RAG Prompt Input"]
  PG --> RS
  RULES --> RS
  RS --> CON
  RS --> EXP
  RS --> OPS
  RS --> AI
```

- Full values remain in Gold for investigation fidelity; redaction is applied at
  read time so evidence traceability is preserved (`DAT-004` AC5).
- Rules are configurable, versioned and audited; masking strategies include
  full mask, partial mask and context-preserving hash.
- AI/RAG prompt input excludes secrets and minimizes personal data (`DAT-004`
  AC3).
- Redaction is consistent across console views, exports and operational
  telemetry (`DAT-004` AC2).

### 6.6 Failure, retry and alerting

- Retention, export and offboarding jobs are idempotent, checkpointed and
  resumable; transient failures retry with bounded backoff.
- Permanent failures are recorded and alerted; a failed deletion is never
  reported as success.
- All lifecycle actions emit retention-action-log entries and, where security
  relevant, immutable audit records.
- Jobs never violate tenant isolation or legal holds on retry.

## 7. Per-Layer Retention Design

### 7.1 Defaults and approved bounds

| Layer | Default | Min | Max |
| :--- | :--- | :--- | :--- |
| Raw source telemetry | 7 days | 1 day | 30 days |
| Silver transport | 7 days | 1 day | 30 days |
| Gold events | 30 days | 7 days | 90 days |
| Detections | 180 days | 90 days | 730 days |
| Incidents | 180 days | 90 days | 730 days |
| Audit records | 365 days | 365 days | 2555 days |
| Operational telemetry | 30 days | 7 days | 90 days |

- Defaults apply unless a tenant administrator sets an override within bounds
  (`DAT-002` AC1/2).
- Out-of-bounds values are rejected and recorded.

### 7.2 Enforcement mechanisms

- **PostgreSQL:** time-range partitions per layer (e.g., daily for raw/Silver,
  monthly for Gold/detections/incidents, yearly for audit); retention drops or
  detaches partitions after archive and legal-hold checks.
- **Redis:** TTL for ephemeral state; never the system of record.
- **Blob archive:** object lifecycle rules for delete (raw/Silver) and cold
  transition (archived classes).
- **Audit:** partition-based retention after the audit obligation; append-only
  and hash-chained.

### 7.3 Retention changes and metadata

- Every retention change is recorded in the immutable audit trail (`DAT-002`
  AC4).
- The Retention Action Log records tenant, data class, action
  (archived/deleted), record count, bytes, timestamp, archive reference and
  policy version, so what was retained or deleted is explainable (`DAT-002`
  AC7).
- The log is distinct from security audit and from operational telemetry.

## 8. Archive and Backup

- Archived and backed-up data is encrypted at rest; integrity is verified with
  checksums/manifests on write and restore (`DAT-005`).
- Restore preserves tenant isolation and audit integrity; restore is tested
  before MVP acceptance (`DAT-005`, `AVL-002`).
- Archive/backup access is role-restricted and audited.
- Cold archive holds Gold/detections/incidents/audit; raw/Silver are deleted
  outright per §6.3.
- Backup retention is bounded; after tenant offboarding, backup copies expire
  within 90 days (`DAT-003`).

## 9. Legal Hold

- The Legal Hold Registry is the single source of truth for hold scope.
- Holds can target a tenant, an incident, a data class or specific records, with
  a reason and lifecycle status.
- Retention and offboarding jobs consult the registry and skip held data; the
  skip is recorded with the hold id.
- Hold changes are immutable audit events; a hold cannot be silently bypassed.

## 10. Tenant Export and Offboarding

- **Export:** authorized tenant users request an export; the job is asynchronous
  with status; the bundle is tenant-scoped and portable with a manifest
  (`DAT-003`, `DAT-006`).
- **Offboarding:** an authorized request starts a resumable orchestration across
  all stores; deletion completes within 30 days; backups expire within 90 days;
  a deletion report is produced and audited; residual data is inaccessible to
  other tenants (`DAT-003`).
- Deletion verification confirms per-store removal and records evidence;
  failures are surfaced, never masked.

## 11. Privacy Minimization and Redaction

- Minimization and redaction are enforced by the shared redaction service at the
  view layer (console, exports, operational telemetry, AI prompts) (`DAT-004`).
- Redaction rules are configurable, versioned and audited; rules preserve enough
  context for evidence traceability (`DAT-004` AC5).
- Secrets are excluded from AI prompt input and from all logs (`DAT-004` AC3,
  `SEC-008`).
- The data-subject request process is a Phase 2+ (production) deliverable
  (`DAT-004` AC6).

## 12. Audit Record Immutability

- Audit records are append-only; the application role has no `UPDATE`/`DELETE`
  on the audit store, and triggers reject modifications (`DAT-007`).
- Tamper evidence uses a hash chain (`prev_hash` + record hash); integrity is
  periodically verified.
- Audit access is role-restricted and itself audited.
- Audit retention uses the approved retention bounds (365-2555 days) and legal
  hold; expired audit is archived to immutable cold storage.
- WORM storage is a Phase 2+ option behind the same audit interface.

## 13. Data Residency and Portability (Phase 2+ Seams)

- `tenant_region` metadata is stored with the tenant and propagated to
  region-aware storage adapters (designed now, single region in MVP).
- No tenant data is replicated outside its region without explicit
  authorization; region assignment changes are audited (`DAT-006`).
- Export uses a documented portable format to support portability.
- Residency compliance evidence is provided to authorized auditors in Phase 2+.

## 14. Security and Tenant Isolation

- `tenant_id` leads composite keys/indexes across stores; lifecycle jobs are
  tenant-scoped (`ADR-0011`).
- Parameterized queries only; telemetry is untrusted input.
- Role-restricted access per data class; secrets via secret manager; never
  hardcoded or logged.
- Archives and backups are encrypted at rest and access-audited.
- Cross-tenant access is impossible in export, deletion and restore paths.

## 15. Observability

- Structured JSON logs with `timestamp`, `level`, `service`, `env`, `tenant_id`,
  `job_id`, data class and policy version; secrets redacted (`OBS-001`).
- Metrics: rows archived, rows deleted, bytes archived/deleted, job duration,
  job failures, legal-hold skips, backup expiry, restore test status
  (`OBS-002`).
- Operational telemetry is kept separate from durable audit and the retention
  action log (`OBS-003`).

## 16. Deployment Topology

- **Phase 1:** scheduled retention/archive jobs and export/offboarding workers as
  separate containers on the single host; PostgreSQL partitioned tables; blob
  lifecycle policies; Redis TTL; encrypted cold archive; single region.
- **Phase 2+:** managed lifecycle policies, cross-region backup/archive, WORM
  audit storage and region-aware storage adapters.

## 17. Component Technical Stack Matrix

| Layer | Phase 1 MVP | Phase 2+ target |
| :--- | :--- | :--- |
| Runtime | Python 3.12, asyncio | Same |
| Scheduler | Dedicated scheduler/cron container (APScheduler) | Managed scheduler |
| Hot store | PostgreSQL 16 with time-range partitions | Managed HA PostgreSQL |
| Partitioning | Native declarative partitioning (pg_partman optional) | Managed partitioning |
| Ephemeral | Redis 7 TTL | Redis Cluster / managed |
| Blob archive | Local filesystem (MVP) / S3-compatible object store + lifecycle | Cloud object storage lifecycle |
| Cold archive | Encrypted S3-compatible cold tier | Cloud cold/WORM tier |
| Audit | Append-only table + hash chain | WORM storage |
| Redaction | Shared service + configurable rule registry | Same, expanded PII classes |
| Observability | structlog, OpenTelemetry, Prometheus | Centralized stack |
| Testing | pytest, lifecycle fixtures, restore tests | Same, expanded |

## 18. Architectural Qualities

### 18.1 Extensibility
- Per-layer retention is policy configuration; new data classes add entries, not
  code.
- Archive, export, redaction and storage are behind adapters.
- `tenant_region` and region-aware adapters unlock Phase 2+ residency without
  redesign.

### 18.2 High Availability and Resilience
- Jobs are idempotent, checkpointed and resumable; failures never produce silent
  partial deletion.
- Legal holds always override deletion, preventing accidental evidence loss.
- Encrypted archives with integrity verification enable recovery (`DAT-005`).
- Tenant isolation is preserved across retry, restore and deletion paths.

### 18.3 Resource Sustainability
- Partition-drop deletion is cheap and avoids row-by-row churn.
- Archive offloads hot-store bloat; TTL bounds ephemeral state.
- Retention and cold-tier policies bound storage growth and cost.

## 19. Key Trade-Offs and Decisions (Confirmed)

| # | Decision | Choice | Source |
| :--- | :--- | :--- | :--- |
| 1 | Retention enforcement | PostgreSQL time partitions + Redis TTL + blob lifecycle | This doc |
| 2 | Legal hold | Per-tenant/per-scope registry overriding retention/deletion | `DAT-002`, `DAT-003` |
| 3 | Expiry: archive vs delete | Archive Gold/detections/incidents/audit; delete raw/Silver outright | This doc |
| 4 | Redaction timing | View-layer redaction; full values retained in Gold | `DAT-004` |
| 5 | Redaction consumers | Shared service for console, export, telemetry and AI prompts | `DAT-004` |
| 6 | Audit immutability | Append-only + hash chain; WORM in Phase 2+ | `DAT-007` |
| 7 | Offboarding | Idempotent cross-store deletion; 30-day delete, 90-day backup expiry | `DAT-003` |
| 8 | Retention metadata | Retention Action Log distinct from audit/ops telemetry | `DAT-002` AC7 |
| 9 | Residency | `tenant_region` metadata + adapter seams now; single region MVP | `DAT-006` |
| 10 | Backup/restore | Encrypted, integrity-verified, restore-tested before MVP | `DAT-005` |
| 11 | Tenant isolation | Application-level leading `tenant_id` keys; RLS later | `ADR-0011` |
| 12 | Archive storage | PostgreSQL + blob/cold archive as system of record | `ADR-0009` |

## 20. Related Decisions (ADRs)

- `ADR-0009`: PostgreSQL + blob archive as the system of record.
- `ADR-0011`: Application-level tenant isolation.
- `ADR-0012`: OCSF schema versioning, rollout and reprocessing.
- `ADR-0023`: Data lifecycle retention and archive
  policy. The decision is fixed in §7, §8 and §19.

## 21. Phase 1 Interface Handoff for @mdr-contract

1. Data classification and sensitivity-tag schema.
2. Retention policy configuration schema (per-layer defaults/bounds, per-tenant
   overrides, policy version).
3. Legal hold record schema.
4. Retention Action Log schema.
5. Archive manifest and checksum schema.
6. Tenant export bundle format, manifest and checksum schema.
7. Offboarding deletion report schema.
8. Redaction rule schema and redaction audit fields.
9. `tenant_region` metadata field and region-aware adapter contract.
10. Audit record hash-chain schema and integrity-verification fields.
11. Golden fixtures for retention, legal hold, archive/restore, export,
    offboarding and redaction scenarios.

## 22. Open Items

None blocking Gate 2. `ADR-0011` and `ADR-0012` are to be approved in the same
Gate 2 as this document. Numeric NFR baselines (retention defaults are fixed by
`DAT-002`; RPO/RTO and cost remain product-owned) do not change this design. The
data-subject request process and multi-region residency are explicitly Phase 2+
deliverables.

## 23. Gate 2 Status

This architecture is `APPROVED - ALL PHASES` with Gate 2 Approval recorded on 2026-11-18. Gate 2 is locked; `/contract` (Gate 3) is now unlocked.
