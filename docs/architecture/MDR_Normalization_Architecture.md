# MDR Normalization Architecture (Silver -> Gold)

Version: 1.0
Status: APPROVED - ALL PHASES
Gate 2 Approval: 2026-11-18
Scope: Phase 1 Windows MVP normalization, with Phase 2+ multi-OS and scale-out
seams.
Gate 1 Reference: `docs/requirements/components/NRM_Normalization_Requirements.md`
(`NRM-001` to `NRM-011`), approved `APPROVED - ALL PHASES` on 2026-11-18.
Related: `docs/architecture/MDR_End_to_End_Architecture.md`,
`docs/architecture/MDR_Backend_Gateway_Architecture.md`,
`docs/adr/ADR-0006` to `ADR-0012`.

Change note (2026-11-25): §6.1 extended with `DET-010` MVP mappings
(account/group/privilege, service 201004, event log 1008, Defender 5019, and
Defender malware explicitly-unmapped). Mapping-only amendment; no component
boundary or data-flow change.

## 1. Purpose and Audience

This document defines the normalization service that transforms validated Silver
JSON into immutable Gold OCSF events. It fixes the normalization boundaries,
mapping/version management, envelope construction, unmapped preservation,
traceability, error handling and reprocessing seams. Detailed OCSF mappings and
schemas are owned by `@mdr-contract`.

Audience: `@mdr-architect`, `@mdr-contract`, `@backend-engineer`,
`@unit-test-engineer`, `@integration-test-engineer`.

## 2. Holistic Scope and Phased Boundaries

### 2.1 Phase 1 (Windows MVP)

- Consume validated Silver JSON from the ingestion gateway.
- Preserve raw source payloads and provenance for forensics and reprocessing.
- Map supported Windows events to pinned **OCSF 1.3.0** and enrich with device
  profile and MDR metadata.
- Build the immutable Gold processing envelope and validate it.
- Preserve unsupported/unmapped events and attributes without loss.
- Standardize timestamps in UTC and retain originals; backend flags clock drift.
- Persist Gold events in PostgreSQL and publish them to the event bus.
- Handle per-event errors without dropping valid events; support controlled
  schema upgrades and rollback.

### 2.2 Phase 2+ (Future)

- Linux/macOS/server mappers added as OS-specific plugins behind the same
  interfaces (`os_type` metadata).
- OCSF version upgrades rolled out with compatibility validation and reprocess
  from archive; optional dedicated document store as read optimization.
- Horizontal normalization workers; additional telemetry sources.

### 2.3 Seams Preserved

- OS-agnostic Gold output; only the mapper layer is OS-specific.
- Versioned Silver/Gold schemas and pinned OCSF version.
- Broker, storage and archive adapters.
- Pluggable mapper registry for new event classes and OS families.

## 3. System Context and External Boundaries

```mermaid
flowchart LR
  GW["Ingestion Gateway<br/>(Silver validated)"] -->|"validated Silver"| NRM["Normalization Worker"]
  NRM -->|"raw/Silver refs"| BLOB[("Bronze/Silver archive")]
  NRM -->|"Gold OCSF + envelope"| DB[("PostgreSQL<br/>Gold SoR")]
  NRM -->|"Gold event"| BUS[("Event Bus")]
  CFG["Config / Schema Version<br/>Manager"] -->|"OCSF version, mappings"| NRM
  NRM -->|"quarantine / DLQ"| DLQ[("DLQ + quarantine")]
  ADMIN["Admin / Ops"] -->|"reprocess request (audited)"| REPRO["Reprocessing Service"]
  REPRO -->|"read archived Silver/Bronze"| BLOB
  REPRO --> NRM
  BUS --> DET["Detection / Correlation"]
```

External boundaries:

- **Ingestion gateway:** supplies Silver that already passed Silver validation
  (`NRM-010`); normalization does not re-authenticate the agent.
- **Event bus:** downstream consumer of Gold events.
- **PostgreSQL:** durable Gold system of record.
- **Blob archive:** Bronze/Silver payloads for reprocessing and evidence.
- **Config/schema version manager:** pinned OCSF version and mapping versions.
- **DLQ/quarantine:** invalid or failed items for inspection and replay.

## 4. Component Catalog and Boundaries

| Component | Responsibility |
| :--- | :--- |
| Normalization Consumer | Consumes validated Silver from the bus via consumer group; enforces idempotency and at-least-once semantics. |
| Mapper Registry | Selects the OS/event-class mapper plugin; Windows MVP mappers for process, file, registry, network, DNS, auth, scheduled job. |
| OCSF Mapper | Maps Silver source fields to OCSF attributes; populates mandatory core fields; records mapping version. |
| Envelope Builder | Wraps the immutable `ocsf_event` with identity, timing, provenance and an empty mutable `pipeline_context`. |
| Gold Validator | Validates the envelope and OCSF object against the pinned schema; rejects malformed output without losing input. |
| Provenance/Traceability Store | Records raw/structured/normalized references keyed by `event_id`; supports retrieval and reprocessing. |
| Schema/Version Manager | Holds the active OCSF version and mapping versions; validates compatibility before activation; supports rollback. |
| Unmapped Handler | Preserves unmappable events/attributes in `unmapped` and links `raw_ref`; records the mapping failure reason. |
| Error/Quarantine Handler | Routes permanent failures to DLQ + quarantine record; retries transient failures with bounded backoff. |
| Reprocessing Service | Re-runs archived Silver/Bronze through the current mappers on audited admin request. |

## 5. High-Level Data Flows

### 5.1 Silver to Gold

```mermaid
sequenceDiagram
  participant BUS as Event Bus
  participant NC as Normalization Consumer
  participant MR as Mapper Registry
  participant MAP as OCSF Mapper
  participant EB as Envelope Builder
  participant V as Gold Validator
  participant DB as PostgreSQL
  participant OBUS as Event Bus (Gold)
  BUS->>NC: validated Silver
  NC->>NC: idempotency check (Redis + DB)
  NC->>MR: select mapper (os_type, class)
  MR->>MAP: map fields to OCSF
  MAP->>EB: ocsf_event + mapping version
  EB->>V: Gold envelope
  V-->>EB: valid or failures
  EB->>DB: persist Gold + provenance
  EB->>OBUS: publish Gold
  NC->>BUS: ack after durable persist/publish
```

### 5.2 Validation and failure routing

- Gold normalization never starts before Silver validation succeeds
  (`NRM-010`).
- Structural/type/required-field failures are distinguished from unmapped
  events (`NRM-005`).
- Transient failures retry with exponential backoff and bounded attempts;
  permanent failures go to DLQ plus a quarantine record with the validation
  reason (`NRM-008`).
- One failing event never blocks unrelated valid events.

### 5.3 Unmapped preservation

- Events without an OCSF class are preserved with raw payload and source
  attributes, associated to tenant/device/source, with a recorded reason
  (`NRM-004`).
- Source attributes without a direct OCSF field are stored in the `unmapped`
  map and linked to `raw_ref`.
- Unmapped events explicitly identified may be evaluated by detection where
  configured; they are never silently discarded.

### 5.4 Timestamps and clock drift

- Preserve original `event_time` and source timezone/offset; convert valid
  timestamps to UTC (`NRM-006`).
- Maintain distinct `event_time`, `collection_time`, `ingest_time` and
  processing timestamps.
- The backend flags drift beyond a configurable threshold; it never rewrites the
  original event time.

### 5.5 Schema upgrade and reprocessing

- OCSF version and mapping versions are explicit and recorded on every Gold
  event (`NRM-009`).
- A new version is validated for compatibility before activation; rollback to
  the previous version is supported.
- Reprocessing archived events is admin-triggered and audited; it reuses the
  same `event_id` with a new mapping/version record to avoid duplicate
  detections.

## 6. Gold Processing Envelope

```json
{
  "wrapper_version": "1.0",
  "tenant_id": "...",
  "agent_id": "...",
  "device_id": "...",
  "event_id": "...",
  "trace_id": "...",
  "idempotency_key": "{tenant_id}:{event_id}:{stage}:{rule_version}",
  "event_time": "UTC ISO-8601",
  "ingest_time": "UTC ISO-8601",
  "processing_timestamps": {},
  "source_provenance": {
    "os_type": "windows",
    "collector_channel": "...",
    "provider": "...",
    "raw_ref": "...",
    "silver_ref": "..."
  },
  "ocsf_event": { "immutable": true },
  "pipeline_context": {}
}
```

- `ocsf_event` is strictly immutable after creation; all downstream output
  (pattern matches, correlation refs, enrichment, risk) lives in
  `pipeline_context` (`NRM-011`).
- Mandatory OCSF core fields include `category_uid`, `category_name`,
  `class_uid`, `class_name`, `activity_id`, `activity_name`,
  `type_uid` (`class_uid * 100 + activity_id`), `time` (UTC epoch ms),
  `timezone_offset` (0), `severity_id`, `status_id`, `metadata`
  (`version`, `product`, `uid = event_id`) and `device`
  (`uid`, `hostname`, `os`, `ip`).

### 6.1 Windows MVP OCSF mappings

Core OCSF 1.3.0 is pinned. `Windows Service Activity (201004)` and the registry
classes are part of the OCSF `win` extension, pinned at v1.3.0 and recorded in
event metadata.

| Telemetry | OCSF class |
| :--- | :--- |
| Process create/exit | Process Activity (1007) |
| File create/modify/delete | File System Activity (1001) |
| Registry key/value changes | Registry Activity (201001) |
| TCP/UDP connections | Network Activity (4001) |
| DNS queries | DNS Activity (4003) |
| Logon/auth events (4624, 4625, 4648) | Authentication (3002) |
| Privileges assigned to new logon (4672) | Authorize Session (3003) |
| Account lockout (4740) | Account Change (3001) |
| Account changes (4720-4726, 4738, 4741, 4742, 4767) | Account Change (3001) |
| Group membership (4728/4729/4732/4733/4756) | Group Management (3006) |
| Scheduled tasks (4698, 4700-4702) | Scheduled Job Activity (1006) |
| Service installed (4697, 7045) | Windows Service Activity (201004, win ext) |
| Security log cleared (1102) | Event Log Activity (1008) |
| Defender protection changes (5000-5013) | Device Config State Change (5019) |
| Defender malware alerts (1116-1119) | Explicitly-unmapped (no OCSF class) |

Mapping decisions (`DET-010` MVP):

- **Defender malware alerts (1116-1119) are explicitly identified as unmapped.**
  They are preserved with declared source attributes and evaluated by detection
  through the unmapped path (`NRM-004` AC8, `DET-001`). They are never normalized
  into `Detection Finding (2004)`, which is the detection engine's output layer,
  to preserve the Silver -> Gold -> finding boundary.
- **Defender protection changes (5000-5013) map to `Device Config State Change
  (5019)`** (`activity_id=1 Log`; `state_id` 1 Disabled / 2 Enabled / 99 Other).
  A blocked tamper attempt (5013) is recorded with `action_id=2 Denied` and never
  as `state_id=1 Disabled`. Whether a change weakens protection is decided by
  detection configuration, not by normalization.
- **Service install events (4697, 7045) map to `Windows Service Activity (201004)`
  activity `1 Create`** rather than `Scheduled Job Activity (1006)`.
- Account, group, privilege and log-clear events use the dedicated IAM/System
  classes above; Event Templates are expected to target a single `class_uid`
  (multi-class coverage is split into separate templates).

## 7. Messaging and Persistence

- **Consumption:** consumer group per normalizer instance
  (`cg.normalization`), at-least-once, `XAUTOCLAIM` recovery, bounded trimming.
- **Idempotency:** Redis `SET NX EX` hot path plus a PostgreSQL unique
  constraint on `(tenant_id, event_id, stage)` as durable backstop.
- **Persistence:** Gold events/summaries in PostgreSQL with `JSONB` for flexible
  OCSF attributes and typed indexed columns for `tenant_id`, `os_type`,
  `event_id`, `device_uid`, `class_uid`, `event_time`, `status`, `severity`.
- **Archive:** raw/Silver payloads in the blob archive referenced by
  `raw_ref`/`silver_ref`.
- **Migrations:** forward-only; no auto-create DDL in production.
- **DLQ:** `<stream>.dlq` with failure metadata; quarantine records in
  PostgreSQL for operational inspection.

## 8. Security and Tenant Isolation

- Application-level tenant scoping with `tenant_id` leading composite keys and
  indexes (ADR-0011); RAG/filters unaffected here but downstream Gold carries
  `tenant_id`.
- Parameterized queries only; telemetry is untrusted input.
- Normalization never trusts agent-supplied tenant metadata over the
  gateway-verified tenant binding.
- Secrets via environment/secret manager; no secrets in logs.
- Gold event and audit immutability enforced at the repository layer.

## 9. Observability

- Structured JSON logs with `tenant_id`, `trace_id`, `event_id`, class and
  mapping version.
- W3C trace propagation from Silver consumption through Gold publication.
- `/healthz`, `/readyz`, `/metrics`: normalization throughput, mapping failures,
  unmapped rate, validation failures, retry counts, DLQ rate, consumer lag and
  active version.
- Separate operational telemetry from durable audit records.

## 10. Deployment Topology

- **Phase 1:** a normalizer container on the single host consuming from Redis
  Streams; PostgreSQL, Redis and blob archive as shared data plane.
- **Phase 2+:** multiple stateless normalizer replicas in a consumer group;
  Kafka/Event Hubs; managed HA PostgreSQL/Redis.

## 11. Component Technical Stack Matrix

| Layer | Phase 1 MVP | Phase 2+ target |
| :--- | :--- | :--- |
| Runtime | Python 3.12, asyncio | Same |
| Framework | FastAPI service bootstrap, Pydantic v2 models | Same |
| Broker | Redis Streams via `EventBus` adapter | Kafka / Azure Event Hubs |
| OCSF | OCSF 1.3.0 pinned, Pydantic validation | Versioned upgrades |
| Mapping | Windows mapper plugins behind a registry interface | Linux/macOS/server plugins |
| Persistence | PostgreSQL 16 (`JSONB`, typed indexes), asyncpg/SQLAlchemy | Managed HA PostgreSQL |
| Migrations | Alembic (forward-only) | Same |
| Idempotency | Redis `SET NX EX` + DB unique constraint | Same |
| Archive | Local/S3-compatible object store | Cloud object storage |
| Observability | structlog, OpenTelemetry, Prometheus | Centralized stack |
| Testing | pytest, golden OCSF fixtures | Same, expanded OS coverage |

## 12. Architectural Qualities

### 12.1 Extensibility
- Mapper registry + OS/class plugins; new OS or event class without touching the
  consumer or envelope builder.
- Versioned Silver/Gold/OCSF schemas with controlled upgrades.
- Storage, archive and broker adapters.

### 12.2 High Availability and Resilience
- Stateless workers in a consumer group scale horizontally; state externalized
  to Redis/DB.
- At-least-once with idempotency prevents duplicate Gold events.
- Per-event error isolation; DLQ + quarantine; transient retry with backoff.
- Version rollback avoids stuck normalization after a bad upgrade.

### 12.3 Resource Sustainability
- Bounded consumer batch sizes and connection pools.
- Archive offloads payload bloat from the SoR.
- TTL/retention for idempotency and quarantine records; efficient batch
  persistence.

## 13. Key Trade-Offs and Decisions (Confirmed)

| # | Decision | Choice | Source |
| :--- | :--- | :--- | :--- |
| 1 | OCSF pin | 1.3.0 | End-to-end doc |
| 2 | Normalization placement | Separate worker via event bus | This doc |
| 3 | Silver validation owner | Ingestion service; normalizer trusts validated input | NRM-010 |
| 4 | Gold persistence shape | Full JSONB + typed indexed keys | ADR-0009 |
| 5 | Unmapped handling | `unmapped` map + raw archive | NRM-004 |
| 6 | Schema upgrade | Versioned rollout + rollback + reprocess | ADR-0012 |
| 7 | Failure routing | DLQ + PostgreSQL quarantine record | This doc |
| 8 | Clock drift | Backend flag beyond configurable threshold | Agent doc / NRM-006 |
| 9 | Idempotency | Redis + DB unique backstop | Backend doc |
| 10 | Worker scaling | Consumer group, at-least-once + idempotency | ADR-0007 |
| 11 | Multi-OS mapping | OS-specific plugins behind a registry | This doc |
| 12 | Reprocessing trigger | Admin-triggered with audit | ADR-0012 |

## 14. Related Decisions

- `ADR-0006`: pgvector + PostgreSQL FTS for RAG retrieval.
- `ADR-0007`: Redis Streams MVP with Kafka migration thresholds.
- `ADR-0009`: PostgreSQL + blob archive for Gold persistence.
- `ADR-0011`: Application-level tenant isolation.
- `ADR-0012`: OCSF schema versioning, rollout and reprocessing.

## 15. Phase 1 Interface Handoff for @mdr-contract

1. Silver contract consumption and validation handoff boundary.
2. Gold processing envelope schema (immutable `ocsf_event` + `pipeline_context`).
3. OCSF 1.3.0 mapping tables for Windows event classes and mandatory fields.
4. `unmapped` structure and provenance/`raw_ref`/`silver_ref` schemas.
5. Mapping-version and OCSF-version metadata fields.
6. Quarantine record and DLQ payload schemas for normalization failures.
7. Reprocessing request/result schema and audit fields.
8. Idempotency key and trace field definitions.
9. Golden Silver->Gold fixtures for supported and unmapped events.

## 16. Gate 2 Status

This architecture is `APPROVED - ALL PHASES` with Gate 2 Approval recorded on 2026-11-18. Gate 2 is locked; `/contract` (Gate 3) is now unlocked.
