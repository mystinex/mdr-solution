# MDR Platform — End-to-End Architecture

Version: 2.1
Status: APPROVED - ALL PHASES
Gate 2 Approval: 2026-11-26
Scope: Phase 1 Windows MVP, holistic across Phase 2+ multi-OS and scale-out seams.
Gate 1 Reference: `docs/requirements/MDR_Product_Requirements.md`,
`docs/requirements/components/MDR_NFR_Requirements.md` (`PRF-*`, `SCL-*`,
`REL-*`, `SEC-*`, `AVL-*`, `AUD-*`, `MNT-*`, `CST-*`, `OBS-*`) and all component
requirements approved `APPROVED - ALL PHASES` on 2026-11-18.
Supersedes: v2.0 (`APPROVED - ALL PHASES`, Gate 2 2026-11-18) and v1.0. This
revision adds explicit non-MITRE classification, coverage-metric hygiene and
audited retroactive MITRE attribution across the pipeline; Gate 2 is locked as
of 2026-11-26.
Related: `AGT_Windows_Endpoint_Agent_Architecture.md`,
`MDR_Backend_Gateway_Architecture.md`,
`MDR_Normalization_Architecture.md`, `MDR_Detection_Architecture.md`,
`MDR_Correlation_Architecture.md`, `MIT_RET_AI_Enrichment_Architecture.md`,
`MDR_Data_Lifecycle_Architecture.md`, `MDR_IAM_Tenancy_Architecture.md`,
`MDR_UI_Console_Architecture.md`, `MDR_Console_API_Architecture.md`, and
`docs/adr/ADR-0001` to `ADR-0016`.

## 1. Purpose and Audience

This document is the shared end-to-end architecture for the MDR platform. It
fixes the seams that must not drift — data layers, component ownership, data
flows, persistence/broker topology, security/tenant isolation, observability and
the Phase 1 interface handoff — while leaving concrete schemas to
`@mdr-contract` and implementation detail to the engineering agents.

Audience: `@mdr-architect`, `@mdr-contract`, `@windows-endpoint-agent`,
`@backend-engineer`, `@frontend-engineer`, `@rag-*`, and test/CI agents.

## 2. Document Status and Supersession

- This revision is **APPROVED - ALL PHASES**. Gate 2 is locked.
- All module architecture documents referenced above are approved `APPROVED - ALL PHASES` under the same Gate 2.
- `ADR-0011`, `ADR-0012` and the ADR set identified in §20 are `APPROVED - ALL PHASES` under Gate 2.
- The previous `APPROVED - ALL PHASES` v1.0 remains the historical record; this
  file replaces it on disk at the user's explicit instruction.

## 3. Holistic Scope and Phased Boundaries

### 3.1 Phase 1 (Windows MVP)

- Windows 10/11 endpoints; target 100 concurrently connected endpoints;
  sustained ≥250 events/s peak and 10M events/day at the reference workload
  (`SCL-001`).
- Single-host deployment (Docker Compose) with independently deployable,
  independently versioned service containers sharing PostgreSQL and Redis
  (`SCL-002`, `MNT-003`).
- Windows endpoint agent (Rust, single process, Tokio) producing Silver JSON
  over outbound WSS/TLS 1.3 with encrypted bounded local buffering
  (`AGT_*`, `SEC-001/002/003`, `REL-003`).
- Backend: Silver validation and archive, Gold OCSF 1.3.0 normalization,
  five-stage detection/correlation, non-blocking MITRE RAG, deterministic
  Python+JSON risk scoring, incident building, Teams notifications, Console API
  (REST + WebSocket), analyst/admin console, IAM/RBAC, data lifecycle and audit.
- Multi-tenant logical isolation with application-level `tenant_id` leading
  keys and reject-and-audit cross-tenant attempts (`SEC-005`, `ADR-0011`).
- MVP NFR envelope: agent budgets (`PRF-001/002/004`), P0 latency
  (`PRF-003`), correlation/incident RPO 15 min / RTO 30 min (`REL-005`),
  platform backup RPO 1 h / RTO 4 h (`AVL-002`), monthly cost $80–120
  (`CST-001`), 99.9% availability is a Production target (`AVL-003`).

### 3.2 Phase 2+ (Future)

- Linux/macOS endpoints and on-prem/cloud servers through new collectors behind
  the existing Silver contract and OS-agnostic Gold processing.
- 1,000 then 10,000+ endpoints; stateless horizontal scale-out on Azure
  Container Apps/AKS; Kafka or Azure Event Hubs replacing Redis Streams
  (`SCL-004/005/006`, `ADR-0007`).
- Managed HA PostgreSQL/Redis, PostgreSQL RLS defense-in-depth, WORM audit,
  managed KMS, multi-region residency (`ADR-0011`, `DAT-006`).
- Enterprise SSO/SCIM, WebAuthn, custom per-tenant roles (`IAM-007`).
- Agent operational actions (health/diagnostics/policy refresh), full
  detection-content editor, additional notification channels, dedicated vector
  store and multi-provider LLM.
- 99.9% monthly availability without single points of failure, RPO 15 min /
  RTO 1 h and tested disaster recovery (`AVL-003`).

### 3.3 Seams Preserved

- OS-agnostic Gold OCSF processing with `os_type` metadata.
- Broker-agnostic `EventBus`/`MessageBroker` abstraction.
- Repository/archive/redaction adapters for storage and privacy.
- Versioned Silver/policy/OCSF schemas with negotiated upgrades.
- Collector trait boundary in the agent; mapper registry in normalization.
- Transport-agnostic Console API (REST/WebSocket behind an interface).

## 4. Architectural Principles and Invariants

1. **Data layers:** Bronze (raw OS source) → Silver (agent-enriched JSON) →
   Gold (normalized OCSF at backend ingestion). Gold normalization happens
   before any detection.
2. **Immutability:** `ocsf_event` is strictly immutable; all downstream output
   lives in `pipeline_context`.
3. **Time:** UTC everywhere; distinguish `event_time` (endpoint), `ingest_time`
   (backend) and processing timestamps; never rewrite `event_time`; flag clock
   drift.
4. **Identity:** propagate `tenant_id`, `agent_id`, `device_id`, `event_id`,
   `trace_id`, `idempotency_key` across every boundary; reject/quarantine
   missing or conflicting identity (`REL-007`). **Identity model:** `agent_id`
   identifies the agent *software instance* (credentials, policy, health,
   command dispatch); `device_id` identifies the endpoint *asset* (profile,
   correlation, incidents). The two are distinct and server-generated
   (`SEC-002`, `ADR-0010`/`ADR-0011`): an agent reinstall creates a new
   `agent_id` but reconciles to the existing `device_id`, so asset history
   survives. Correlation and incidents key on `device_id`, not `agent_id`.
5. **Tenant isolation:** enforce `tenant_id` in DB, Redis, streams, RAG filters
   and APIs; reject and audit cross-tenant attempts (`SEC-005`, `ADR-0011`).
6. **Detection separation:** Event/Pattern/Correlation templates and maps are
   five decoupled configuration types.
7. **Determinism:** risk scoring is deterministic and configuration-driven;
   LLMs never compute authoritative risk.
8. **Non-blocking AI:** MITRE RAG is optional and must never block detection,
   correlation, scoring or incident creation.
9. **Untrusted input:** all telemetry and retrieved documents are hostile input.
10. **Observability vs audit:** operational telemetry is separate from durable
    security/audit records.
11. **At-least-once, idempotent:** durable delivery, deterministic idempotency,
    post-persistence acknowledgement, bounded retry and DLQ.
12. **Configuration over code:** detection content, retention, rate limits,
    thresholds and policies are versioned configuration.

## 5. NFR-Driven Design Constraints

| NFR family | Design mechanism | Primary components |
| :--- | :--- | :--- |
| Performance (`PRF-001/002/004`) | Agent resource governor; SQLite priority buffer; batch compression; per-priority wakeups; reference workload documented before acceptance | Agent, Transport |
| P0 latency (`PRF-003`) | P0 bypasses P1/P2 scheduling; priority driven by the detection content catalog, not hardcoded | Agent, Buffer, Detection content |
| Battery (`PRF-005/006`) | Battery-saver reduces non-critical collection/transmission; P0 unaffected | Agent Resource Governor |
| Scalability (`SCL-001/002`) | 100 endpoints, 250 ev/s, 10M/day; independent service containers on one host | All |
| Correlation correctness (`SCL-003`) | Per-`(tenant, device/group)` processing; no global ordering; deterministic activity ids | Correlation |
| Production scale/portability (`SCL-004/005/006`) | Stateless workers, consumer groups, broker/archive adapters | All |
| Reliability (`REL-001/002/003`) | User-space service; restart policy (3/10 min) then fail-passive; encrypted durable offline buffer | Agent |
| Durable idempotent processing (`REL-004/005/007`) | At-least-once, Redis+DB idempotency, completed results persisted to PostgreSQL, AOF for active state | Ingestion, Normalization, Detection, Correlation, Incident |
| DLQ/replay (`REL-006`) | `<stream>.dlq` + quarantine, admin replay, idempotent, audited | All consumers |
| Security (`SEC-001..008`) | WSS/TLS 1.3, per-agent credentials, AES-256 at rest, memory hygiene, schema-validated content, secrets manager | Agent, Gateway, IAM, Detection |
| Availability (`AVL-001/002/003`) | Auto-reconnect, encrypted tested backups (RPO 1 h/RTO 4 h MVP), prod no-SPOF RPO 15 min/RTO 1 h | Agent, Data Lifecycle, Platform |
| Auditability (`AUD-001/002/003`) | Retain raw/normalized/rule ids/versions/evidence; incident audit history; encrypted agent log | Normalization, Detection, Incident, Agent |
| Maintainability (`MNT-001/002/003`) | Config-driven content, shared versioned contracts, independent deployment, notification isolation | Detection, Contract, All services |
| Cost (`CST-001`) | Right-sized single host; per-component/tenant cost attribution; production projection documented | Platform |
| Observability (`OBS-001/002/003`) | Structured JSON logs, W3C traces, metrics, configurable alerts; audit separated | All |

## 6. System Context and External Boundaries

```mermaid
flowchart LR
  subgraph Endpoint["Endpoint (Windows MVP)"]
    AG["Windows Endpoint Agent<br/>Rust, WSS, SQLite buffer"]
  end
  subgraph Backend["MDR Backend (single-host MVP)"]
    GW["Agent Gateway /<br/>Silver Ingestion"]
    NRM["Gold OCSF Normalization"]
    RT["Event Router / Validator"]
    PAT["Pattern Engine"]
    COR["Correlation Engine"]
    RAG["MITRE RAG (non-blocking)"]
    RSK["Risk Scorer (Python + JSON)"]
    INC["Incident Builder"]
    NTF["Notification Service (Teams)"]
    API["Console API + WS push"]
    UI["Analyst/Admin Console (React/TS)"]
    IAM["IAM / Auth / RBAC"]
    LC["Policy / Lifecycle / Command"]
    DL["Data Lifecycle / Retention"]
    DB[("PostgreSQL<br/>Gold SoR + audit + log")]
    REDIS[("Redis<br/>Streams + ephemeral state")]
    BLOB[("Bronze/Silver archive")]
    COLD[("Encrypted cold archive")]
  end
  LLM["LLM Provider (external)"]
  TEAMS["Microsoft Teams (external)"]

  AG -->|"Silver JSON over WSS/TLS 1.3"| GW
  GW --> NRM --> RT --> PAT
  PAT --> COR
  PAT --> RSK
  COR --> RSK
  RSK --> RAG
  RAG --> INC
  RSK --> INC
  INC --> NTF
  INC --> API --> UI
  GW --> BLOB
  GW --> DB
  NRM --> DB
  PAT --> DB
  COR --> REDIS
  API --> DB
  API --> REDIS
  API --> IAM
  IAM --> DB
  IAM --> REDIS
  LC --> AG
  LC --> DB
  RAG --> LLM
  NTF --> TEAMS
  DL --> DB
  DL --> BLOB
  DL --> COLD
  DL --> REDIS
```

External boundaries:

- **Endpoint agents:** outbound-only authenticated WSS clients; never accept
  inbound management connections (`SEC-001`, `AVL-001`, `ADR-0002`).
- **Analyst/Admin console:** React/TS SPA; talks only to the Console API over
  HTTPS/WSS (`ADR-0008`).
- **Console API:** tenant-scoped REST + authenticated WebSocket; delegates to
  IAM and domain services; never owns detection/scoring (`BKD-004`, `BKD-008`).
- **IAM/Auth:** self-hosted MVP login/MFA/tokens/RBAC/tenant registry/MSP
  delegation/agent enrollment (`IAM-*`).
- **Domain services:** normalization, detection, correlation, RAG, risk,
  incident, notification, policy/lifecycle, data lifecycle.
- **Data plane:** PostgreSQL (Gold SoR, findings, incidents, configs, audit,
  notification log), Redis (streams, sessions, correlation windows, rate limits,
  hot cache, pub/sub), blob archive (Bronze/Silver), encrypted cold archive.
- **External providers:** Microsoft Teams (notification), LLM provider (RAG,
  behind provider interface); future IdP/SSO, SCIM, cloud object storage.
- **Secret manager / KMS:** deployment and secret boundary; never hardcoded.

## 7. Data Layers and Lifecycle

```mermaid
sequenceDiagram
  participant OS as Windows sources
  participant AG as Endpoint Agent
  participant GW as Ingestion
  participant NRM as Normalization
  participant BUS as Event Bus
  participant DET as Detection/Correlation
  participant RAG as MITRE RAG
  participant RSK as Risk Scorer
  participant INC as Incident Builder
  participant NTF as Notifications
  participant API as Console/WS
  OS->>AG: Bronze telemetry
  AG->>GW: Silver JSON (WSS)
  GW->>GW: validate Silver, archive, trace, dedupe
  GW->>NRM: validated Silver
  NRM->>BUS: Gold OCSF envelope (immutable)
  BUS->>DET: Gold events
  DET->>RSK: DetectionFinding
  RSK->>RAG: optional enrichment (non-blocking)
  RAG-->>RSK: evidence / timeout / unavailable
  RSK->>INC: scored finding
  INC->>NTF: incident
  INC->>API: real-time push
```

- **Bronze:** raw OS telemetry archived in blob store, referenced by `raw_ref`.
- **Silver:** agent-enriched JSON, validated against the Silver contract and
  archived for reprocessing.
- **Gold:** OCSF 1.3.0 event wrapped in the processing envelope; persisted in
  PostgreSQL as the system of record. `ocsf_event` immutable; downstream output
  in `pipeline_context`.
- **Retention (MVP defaults):** raw/Silver 7 days (delete outright), Gold 30
  days, detections/incidents 180 days, audit 365 days (archive cold), ops
  telemetry 30 days (delete). Legal hold overrides retention/deletion; tenant
  overrides within approved bounds (`DAT-002`, `DAT-003`).
- **Reprocessing:** Gold-only from archived Silver/Bronze, admin-triggered and
  audited; reuses `event_id`; detection/correlation are **not** re-triggered in
  the MVP (`ADR-0012`).

## 8. Component Catalog and Boundaries

| Component | Owns | Must not own |
| :--- | :--- | :--- |
| Windows Endpoint Agent | Bronze→Silver, buffering, WSS transport, profile, policy apply, credential store, resource governance | Detection, scoring, incidents |
| Ingestion / Agent Gateway | Authenticate agent, validate Silver, archive, traceability refs, dedupe, publish | Detection logic, OCSF mapping |
| Gold Normalization | Silver→OCSF 1.3.0 mapping, envelope creation, unmapped preservation, provenance | Detection, scoring |
| Event Router/Validator | EventTemplate matching, unmapped identification, PatternMap routing | Detection predicates |
| Pattern Engine | Stateless PatternTemplate evaluation; direct detections and correlation signals | Correlation state |
| Correlation Engine | Stateful windows/sequences/thresholds in Redis, completion policy, expiry audit | Rule authoring, scoring |
| MITRE RAG | Hybrid retrieval, rerank, evidence-grounded generation, citations, enrichment status | Detection, scoring authority |
| Risk Scorer | Deterministic Python+JSON scoring and explanation | LLM-based scoring |
| Incident Builder | Consolidate `DetectionFinding` into incidents, notify | Re-run detection/correlation/RAG/scoring |
| Notification Service | Teams delivery by severity/status | Incident content authoring |
| Console API | Tenant-scoped REST + WS push + catch-up + rate limits + idempotency | Business/detection logic |
| Analyst/Admin Console | UI, tenant/MSP views, XSS-safe rendering, real-time client | Detection |
| IAM/Auth/RBAC | Tenants, users, roles, MFA, tokens, delegation, enrollment, identity audit | Detection, tenant data content |
| Policy/Lifecycle/Command | Policy versioning/distribution, activation, credential revocation, command dispatch (feature-gated) | Telemetry processing |
| Data Lifecycle | Classification, retention, redaction, archive, legal hold, export, offboarding | Detection, scoring, incidents |
| Health/Ops | `/healthz`, `/readyz`, `/metrics`, trace propagation | Durable audit |

**Identity ownership:** the agent reports its local instance GUID and OS machine
GUID; the backend is authoritative for the tenant-scoped `agent_id` (software
instance) and `device_id` (asset), and reconciles re-registration to the same
`device_id` rather than creating a duplicate (see §4 identity model).

## 9. Module Architecture Summaries

### 9.1 Windows Endpoint Agent (Rust)
Single multithreaded process; Windows SCM lifecycle; collector adapters behind a
`Collector` trait; Bronze decoder; Silver enricher/serializer; SQLite priority
buffer with P0/P1/P2 lanes (500 MB/72 h default, 100 MB–2 GB configurable);
AES-256-GCM at rest with DPAPI/CNG key protection; outbound WSS (TLS 1.2+
preferring 1.3); idempotent retry with backoff; policy apply and rollback;
resource governor; fail-passive (3 restarts/10 min). Single-tenant per endpoint.
Reference: `AGT_Windows_Endpoint_Agent_Architecture.md`.

### 9.2 Ingestion, Normalization and Bus
- Ingestion terminates agent WSS, validates Silver, archives Bronze/Silver,
  writes provenance/trace refs, dedupes, publishes to the bus, and acks only
  after durable persistence.
- Normalization maps Silver to pinned OCSF 1.3.0 through a mapper registry,
  builds the immutable Gold envelope, preserves unmapped events/attributes,
  records mapping/OCSF versions, and publishes Gold.
- Consumers use `cg.<service>` groups, `XAUTOCLAIM`, bounded trimming and
  Redis+PostgreSQL idempotency.
References: `MDR_Backend_Gateway_Architecture.md`,
`MDR_Normalization_Architecture.md`.

### 9.3 Detection and Correlation
Five decoupled content types evaluated only on Gold: EventTemplate → PatternMap
→ PatternTemplate → CorrelationMap → CorrelationTemplate. Pattern evaluation is
stateless and independent of correlation; correlation is stateful with
`group_by_keys`, completion policy (`immediate_on_threshold` |
`window_close`), drift tolerance, dedup and exactly-one-result semantics.
Completed results are persisted before publication. References:
`MDR_Detection_Architecture.md`, `MDR_Correlation_Architecture.md`.

### 9.4 MITRE RAG (Non-Blocking)
Downstream of risk scoring; hybrid PostgreSQL FTS + pgvector retrieval with
tenant/`knowledge_visibility`/`os_type` filters, cross-encoder reranking, LLM
generation behind a provider interface (5 s timeout, 4K-token budget). Output
separates `confirmed_observations`, `evidence_supported_interpretations`,
`hypotheses`, `missing_evidence`, `knowledge_refs`, `model_metadata`,
`enrichment_status`, `classification_category` and `classification_reason`.
Findings without an accepted technique mapping receive an explicit non-MITRE
category; ATT&CK coverage metrics exclude non-MITRE activity. Failures never
block the pipeline. Reference: `MIT_RET_AI_Enrichment_Architecture.md`.

### 9.5 Risk Scoring and Incident Building
Risk scorer is Python + versioned JSON configs; keeps `detection_confidence`,
`mitre_mapping_confidence` and `risk_score`/`severity` distinct; emits
`factors: [{ name, weight, value, reason }]`; ignores RAG when unavailable.
Incident Builder consumes the single `DetectionFinding` contract
(`origin_type: single_pattern | correlated_sequence`), consolidates incidents,
preserves automated non-MITRE classification and `rag_suggested_techniques[]`,
supports audited retroactive `confirmed_mitre_techniques[]`, records audit
history, publishes notifications and real-time frames; never re-runs upstream
stages.

### 9.6 Console API and UI
Console API is a dedicated stateless FastAPI container exposing `/api/v1`
REST + authenticated WebSocket. It enforces JWT auth, tenant scoping, RBAC,
layered rate limits, idempotency and optimistic concurrency; provides incident
read/update, evidence, agent/device read, detection-content lifecycle, admin and
notification surfaces; pushes lightweight notifications with durable catch-up
and polling fallback. UI is a React/TS SPA with typed contract-first client,
TanStack Query, role/tenant guards and XSS-safe rendering. References:
`MDR_Console_API_Architecture.md`, `MDR_UI_Console_Architecture.md`.

### 9.7 IAM, Policy and Data Lifecycle
IAM provides tenants, users, roles/permissions, TOTP MFA, JWT+refresh, session
epoch revocation, MSP delegation, agent enrollment and identity audit. Policy
lifecycle versions/distributes agent policy and drives agent activation;
command dispatch is designed but feature-gated off in the MVP. Data lifecycle
classifies, retains, redacts, archives, holds, exports and offboards; redaction
is view-layer with full values retained in Gold. References:
`MDR_IAM_Tenancy_Architecture.md`, `MDR_Data_Lifecycle_Architecture.md`.

## 10. Five-Stage Detection and Correlation

Strictly decoupled configuration types, evaluated only on Gold events:

1. **EventTemplate** — validates event types and required attributes (mapped and
   explicitly identified unmapped); no routing or detection logic.
2. **PatternMap** — routes EventTemplate to PatternTemplate only.
3. **PatternTemplate** — stateless predicates on `ocsf_event`; emits a direct
   detection, correlation signal, or both; independent of correlation.
4. **CorrelationMap** — routes pattern matches to CorrelationTemplate only.
5. **CorrelationTemplate** — stateful sequence/threshold/time-window/ordering/
   duplicate/clock-drift rules with `group_by_keys` and completion policy.

Unmapped events are detected only when **explicitly identified** by
normalization and opted in by a template (§19 item 19). Invalid content is
rejected at validation; an invalid scenario never blocks others.

## 11. MITRE RAG (Non-Blocking)

- Lifecycle separation: ingestion/indexing vs query-time retrieval/reranking/
  generation; offline evaluation separate from pipeline.
- Hybrid retrieval (lexical + vector) with tenant and knowledge-visibility
  metadata filters; reranking; evidence-grounded generation.
- Output classes and citations as §9.4; `enrichment_status` ∈
  `completed | degraded | unavailable | timeout` propagated to the incident.
- Every finding carries `classification_category` (`mitre_attack` or an explicit
  non-MITRE category) and `classification_reason`; assignments are immutable-
  audited and excluded from ATT&CK coverage when non-MITRE.
- Timeouts/outages never block detection, correlation, scoring or incidents.
- MVP vector store: pgvector inside PostgreSQL (`ADR-0006`).

## 12. Risk Scoring and Incident Building

- Risk is deterministic, explainable and configuration-driven; LLMs never
  compute the authoritative score; ungrounded hypotheses never inflate it.
- `detection_confidence`, `mitre_mapping_confidence` and
  `risk_score`/`severity` remain distinct.
- Non-MITRE classification is recorded for traceability but never changes
  scoring inputs; non-MITRE findings are scored deterministically from detection
  evidence (`RSK-006`).
- Incident Builder consumes the single `DetectionFinding` contract, consolidates
  factors into incidents, preserves automated classification and suggestions,
  supports audited retroactive confirmed techniques, records audit history, and
  fans out notifications and real-time updates. Notification failure never blocks
  incident creation (`MNT-003`).

## 13. Messaging and Event Envelope

- **Broker abstraction:** domain code depends on an `EventBus`/`MessageBroker`
  interface; Redis Streams in the MVP (`cg.<service>`, `MAXLEN ~`,
  `XAUTOCLAIM`); logical stream names map 1:1 to Kafka topics in Phase 2+
  (`ADR-0007`).
- **Envelope:** `message_id`, `idempotency_key`
  (`{tenant_id}:{event_id}:{stage}:{rule_version}`), `tenant_id`, `trace_id`,
  `partition_key` (`{tenant_id}:{device_uid}` or `{tenant_id}:{correlation_key}`),
  `published_at`, `schema_version`, `attempt`, `payload`.
- **Delivery:** at-least-once; check idempotency before side effects; ack only
  after durable persistence/publication; exponential backoff + jitter;
  permanent errors to `<stream>.dlq` with failure metadata; admin replay is
  idempotent and audited (`REL-004/006/007`).
- **Ordering:** no global ordering across tenants/devices; correlation
  correctness is per `(tenant, group_by_keys)` (`SCL-003`).

## 14. Persistence, Retention and Data Lifecycle

- **PostgreSQL (Gold SoR):** Gold OCSF events/summaries, `DetectionFinding`,
  incidents, investigation timelines, template/map configs, agent/tenant
  registry, immutable audit, pgvector embeddings, Console notification log,
  idempotency backstop. `JSONB` for flexible OCSF/risk attributes; typed,
  indexed columns for `tenant_id`, `os_type`, `event_id`, `device_uid`,
  `class_uid`, `event_time`, `status`, `severity`. Time-range partitions per
  layer for retention.
- **Redis (ephemeral):** streams, idempotency hot path, correlation windows,
  sessions/epoch, rate limits, hot config cache, WS pub/sub. AOF enabled for
  active correlation windows. Never the sole durable store for incidents,
  audit or notification catch-up.
- **Blob/cold archive:** Bronze/Silver payloads and archived Gold/detection/
  incident/audit records, encrypted at rest, integrity-verified, referenced by
  `raw_ref`/`provenance_ref`; restore tested before MVP acceptance
  (`AVL-002`, `DAT-005`). In the MVP the archive adapter may target the local
  filesystem (encrypted, integrity-verified, disk/retention bounded); Phase 2+
  moves to object storage behind the same adapter (`ADR-0027`).
- **Migration:** forward-only (Alembic); no auto-create DDL in production.
- **Multi-tenancy:** `tenant_id NOT NULL` leading composite keys/indexes;
  parameterized queries only (`ADR-0011`).

## 15. Security Architecture

- Strict tenant isolation across DB, Redis, streams, RAG filters and APIs;
  `tenant_id` derived from verified JWT claims and mismatches rejected and
  audited (`SEC-005`, `BKD-004`).
- Agent authentication: tenant enrollment token at first registration; signed
  per-agent bearer tokens bound to tenant/device thereafter; server-generated
  IDs; tokens encrypted at rest; mTLS is Phase 2+ (`SEC-002`, `ADR-0010`).
- TLS 1.3 for all agent traffic, with an alternate secure transport when the
  network blocks the primary (`SEC-001`). For the MVP, the gateway may present a
  deployment-provided self-signed certificate; agents trust it via configured CA
  trust or SPKI pinning and never disable validation (`AGT-007`, `ADR-0026`).
- Agent data at rest encrypted with AES-256; keys protected by OS/hardware
  keystore (`SEC-003`); memory hygiene for secrets (`SEC-004`).
- Analyst APIs: JWT RBAC; canonical roles; explicit `scopes` for platform admin
  and enumerated tenant access; MSP access only via time-bounded delegation
  (`IAM-004/005`).
- Untrusted input: parameterized SQL; XSS-safe UI; strict content validation;
  no arbitrary code/untrusted regex in detection content (`SEC-006`).
- Secret manager only; never hardcoded or logged (`SEC-008`).
- Immutable, hash-chained audit with before/after hashes; audit access audited
  (`DAT-007`, `AUD-002`).

## 16. Observability and Audit

- Structured single-line JSON logs to stdout with `timestamp`, `level`,
  `service`, `env`, `tenant_id`, `trace_id`, `event_id`; secrets/PII redacted
  (`OBS-001`).
- W3C `traceparent`/`trace_id` propagated across HTTP headers and stream
  envelopes from ingestion to Incident Builder (`REL-007`).
- `/healthz`, `/readyz`, `/metrics`: stage throughput, latency histograms,
  consumer lag, retries, DLQ rates, active correlation windows, enrichment
  availability, notification outcomes (`OBS-001/002`).
- Configurable alerts for ingestion lag, processing failures, DLQ growth,
  enrichment degradation, notification failure and offline/stale agents
  (`OBS-002`).
- Operational telemetry is separate from durable security/audit records
  (`OBS-003`).

## 17. Deployment Topology and Cost

- **Phase 1:** single host, Docker Compose, separate non-root service containers
  (gateway, normalizer, detection/correlation, risk, RAG, incident,
  notification, console API, IAM, policy/lifecycle, data lifecycle, scheduler)
  plus PostgreSQL, Redis, blob/cold archive. Config via environment variables;
  independent image versions; rolling restarts preserve at-least-once delivery
  (`SCL-002`, `MNT-003`).
- **Phase 2+:** stateless services scale horizontally behind a load balancer;
  managed HA PostgreSQL/Redis; Kafka/Event Hubs replaces Redis Streams when
  ADR-0007 thresholds are met; CDN-hosted UI; no architecture uses a stateful
  single point of failure.
- **Cost:** right-sized MVP targeting $80–120/month at 100 endpoints with
  per-component and per-tenant attribution; a production cost projection is
  required before production release (`CST-001`).

- **MVP load validation:** the single-host topology is load-tested at 100
  endpoints, 250 events/s peak and 10M events/day on the reference profile
  (`ADR-0031`) before acceptance; results are recorded and the scale-out trigger
  follows `ADR-0007`.

## 18. Component Technical Stack Matrix

| Component | Phase 1 MVP | Phase 2+ target |
| :--- | :--- | :--- |
| Endpoint Agent | Rust, Tokio, `windows-rs`, `tokio-tungstenite`+`rustls`, SQLite, AES-256-GCM | Linux/macOS impls behind trait |
| Ingestion/Silver Validation | Python 3.12, FastAPI/async, Pydantic v2 | Horizontal replicas |
| Gold Normalization | Python, Pydantic v2, OCSF 1.3.0 pinned, mapper registry | OS-agnostic mappers |
| Event Router / Pattern | Python async workers | Kafka consumers |
| Correlation Engine | Python async, Redis windows, Lua atomic checks, AOF | Scaled consumers |
| MITRE RAG | Python, pgvector + PostgreSQL FTS, reranker, provider-abstracted LLM | Dedicated vector store, multi-provider |
| Risk Scorer | Python + versioned JSON configs | Same, scaled |
| Incident Builder | Python async | Scaled |
| Notification | Python (Teams webhook/Graph via `httpx`) | Slack/email connectors |
| Console API | FastAPI REST + WebSocket + `/api/v1`, contract-first OpenAPI 3.1 | Scaled behind gateway |
| Analyst Console | React + TypeScript (Vite), TanStack Query, Zod, DOMPurify | CDN, expanded design system |
| IAM/Auth | Python/FastAPI, argon2id, PyJWT, pyotp, Redis sessions | External IdP/SSO + SCIM |
| Data Lifecycle | Python, APScheduler, partitioned PostgreSQL, object lifecycle | Managed lifecycle, WORM |
| Broker | Redis Streams via `EventBus` adapter | Kafka / Azure Event Hubs |
| System of record | PostgreSQL 16 (JSONB, typed indexes, pgvector) | Managed HA PostgreSQL |
| Ephemeral state | Redis 7 (AOF) | Redis Cluster / managed |
| Archive | Local/S3-compatible object store + encrypted cold tier | Cloud object storage |
| Migrations | Alembic (forward-only) | Same |
| Observability | structlog JSON, OpenTelemetry, Prometheus | Centralized stack |
| Testing | pytest, Vitest/RTL/Playwright, contract + golden fixtures | Expanded E2E/load |

## 19. Architectural Qualities

### 19.1 Extensibility
- OS collectors behind a trait; new OS via collectors and OCSF mappers only.
- Broker, storage, archive and redaction behind adapters.
- Template/map configuration separated from engines to add detection content
  without code changes (`MNT-001`).
- Versioned Silver/policy/OCSF schemas with negotiated upgrades.
- Contract-first OpenAPI/JSON schemas in `contracts/`; generated models/clients.
- Role/scope-driven authorization lets new roles and machine consumers be added
  without touching handlers.

### 19.2 High Availability and Resilience
- Stateless workers with externalized Redis/DB state scale horizontally
  (`SCL-005`, `AVL-003`).
- At-least-once delivery, idempotency, DLQ, retry backoff, circuit breakers and
  degraded-mode fallbacks (detection continues without RAG).
- Endpoint offline buffering preserves telemetry across outages; auto-reconnect
  within 60 s detection and no re-registration (`AVL-001`).
- Consumer-group claiming recovers stalled messages; completed results persist
  before publication.
- WebSocket reconnect + durable-cursor catch-up + polling fallback; push
  failure never blocks processing.
- Tiered recovery: correlation/incident RPO 15 min/RTO 30 min; platform backup
  RPO 1 h/RTO 4 h; Production no-SPOF RPO 15 min/RTO 1 h.

### 19.3 Resource Sustainability
- Endpoint CPU/RAM/disk/battery/network budgets enforced by the resource
  governor and backend policy (`PRF-001/002/004/005/006`).
- Batch compression on agent transport; batch persistence on backend.
- TTL/retention for Redis, logs, archives and correlation windows; partition-drop
  deletion.
- Right-sized MVP infrastructure; no unnecessary search/graph/service-mesh
  components; per-component/tenant cost attribution (`CST-001`).

## 20. Key Trade-Offs and ADRs

### 20.1 Accepted design decisions (Phase 1 MVP)

| # | Decision | Choice | Rationale |
| :--- | :--- | :--- | :--- |
| 1 | Console API ownership | Dedicated stateless Console API container; ingestion separate | Independent scaling; matches decomposition |
| 2 | API versioning | URL path `/api/v1` | Simple, cacheable, debuggable |
| 3 | Incident concurrency | `version` + `expected_version`/`If-Match`; 409 on mismatch | Prevents silent overwrite |
| 4 | Idempotency | Redis `SET NX EX` 24 h + DB unique backstop; replay original | At-least-once safe |
| 5 | Rate limiting | Layered Redis sliding-window per user then tenant; 429 + Retry-After | Tenant-isolated fairness |
| 6 | Real-time catch-up | Durable per-tenant notification log + Redis Pub/Sub; `catchup_truncated` → REST refresh | No gap-free assumption |
| 7 | Detection content tenancy | `platform`/`tenant` scope + per-tenant `active_version` pointer | Bounded blast radius |
| 8 | Evidence exposure | Paginated evidence + server-side DAT-004 redaction; role-based unmask audited | Fidelity + privacy |
| 9 | Contract authoring | Contract-first OpenAPI 3.1 in `contracts/`; generated models/clients | Single source of truth |
| 10 | WebSocket auth | REST-issued single-use ticket (30 s) + connection caps | No long-lived tokens in URLs |
| 11 | Audit granularity | Mutations + authz failures/cross-tenant; not routine reads | Cost control |
| 12 | Platform admin scope | Explicit `scopes` claim + role; tenants enumerated | Least privilege |
| 13 | Agent operational actions | Design contract now; feature-gate off | Consistent with Command Dispatcher |
| 14 | Cost vs HA | Single-host MVP; defer RLS/WORM/managed KMS to Phase 2+ | Meets $80–120/month |
| 15 | RPO/RTO | Tiered: 15 min/30 min correlation; 1 h/4 h platform; 15 min/1 h prod | Right objective per store |
| 16 | Agent budgets | Resource governor + backend policy; reference workload documented | Measurable acceptance |
| 17 | OCSF reprocessing | Gold-only; no re-detect in MVP; mixed versions with recorded version | Avoids duplicate detections |
| 18 | RAG placement | Synchronous-but-non-blocking after scoring; 5 s/4K; status propagated; risk ignores RAG | Deterministic scoring |
| 19 | Unmapped detection | Opt-in per template only; preserved/archived otherwise | Explicit identification |
| 20 | ADR sequencing | ADR-0011/0012 + ADR-0017–0032 + ADR-0008 addendum approved in one Gate 2 batch | Unblocks Gate 3 |
| 21 | Single-host deployability | Per-service containers on one host sharing PG/Redis; independent image versions | Meets SCL-002/MNT-003 |

### 20.2 Existing ADRs

- `ADR-0001` Device profile collection and refresh lifecycle.
- `ADR-0002` WebSocket (WSS) agent transport.
- `ADR-0003` SQLite buffering with hybrid priority scheduling.
- `ADR-0004` Custom encrypted credential store and rotation.
- `ADR-0005` Single-process multithreaded collector model.
- `ADR-0006` pgvector + PostgreSQL FTS for MVP RAG retrieval.
- `ADR-0007` Redis Streams MVP with Kafka migration thresholds.
- `ADR-0008` WebSocket console real-time push.
- `ADR-0009` PostgreSQL + blob archive for Gold persistence.
- `ADR-0010` Signed per-agent bearer tokens (mTLS Phase 2+).
- `ADR-0011` Application-level tenant isolation.
- `ADR-0012` OCSF schema versioning, rollout and reprocessing.

### 20.3 Recorded ADRs (approved within `ADR-0001`–`ADR-0016`)

- `ADR-0013` Incident Builder design decisions (APPROVED - ALL PHASES).
- `ADR-0014` MITRE ATT&CK AI enrichment design decisions (APPROVED - ALL
  PHASES).
- `ADR-0015` Notification design decisions (APPROVED - ALL PHASES).
- `ADR-0016` Risk scoring design decisions (APPROVED - ALL PHASES).

### 20.4 ADRs recorded at Gate 2

- `ADR-0017` Console API versioning and contract-first authoring.
- `ADR-0018` Idempotency and optimistic concurrency for mutating APIs.
- `ADR-0019` Rate limiting and tenant quotas.
- `ADR-0020` Detection content tenancy and activation.
- `ADR-0021` Evidence access and redaction.
- `ADR-0008` addendum: single-use WebSocket ticket authentication.
- `ADR-0022` Correlation state durability.
- `ADR-0023` Data lifecycle retention and archive policy.
- `ADR-0024` Identity, session and token strategy.
- `ADR-0025` Front-end rendering and real-time strategy.
- `ADR-0026` Self-signed certificate for MVP agent transport.
- `ADR-0027` Local filesystem archives and logs for MVP.
- `ADR-0028` Policy-update-only agent control for MVP.
- `ADR-0029` Detection content import/export bundles.
- `ADR-0030` Late-arrival correlation handling.
- `ADR-0031` Reference endpoint profile and workload.
- `ADR-0032` Backend gateway stack (FastAPI/Python).

`ADR-0001`–`ADR-0032` are recorded with status `APPROVED - ALL PHASES`; Gate 2 approval was recorded on 2026-11-18.

## 21. Phase 1 Interface Handoff List for `@mdr-contract`

1. Silver transport envelope and validation/quarantine rules, including both
   `agent_id` (software instance) and `device_id` (asset) with their distinct
   semantics (§4).
2. Gold event processing envelope (immutable `ocsf_event` + `pipeline_context`).
3. OCSF 1.3.0 pinned mappings for Windows event classes and `unmapped` rules.
4. EventTemplate, PatternMap, PatternTemplate, CorrelationMap,
   CorrelationTemplate schemas (incl. operator registry).
5. `DetectionFinding` contract (`origin_type`, evidence refs, confidence, rule
   stage/id/version).
6. Risk assessment schema (`detection_confidence`, `mitre_mapping_confidence`,
   `classification_category`, `classification_reason`, `risk_score`, `severity`,
   `factors`).
7. RAG output schema (observations/interpretations/hypotheses/missing evidence,
   citations, model metadata, `enrichment_status`, `classification_category`,
   `classification_reason`).
8. Incident, investigation and evidence schemas (with redaction metadata and
   automated/confirmed MITRE attribution fields).
9. Console REST/OpenAPI (`/api/v1`), error envelope, pagination/filtering/sorting
   conventions, idempotency and concurrency contracts, rate-limit headers.
10. WebSocket ticket/frame schema and durable catch-up cursor contract
    (`catchup_truncated`).
11. Detection content scope/`active_version` and validation/activation/rollback
    DTOs.
12. Agent registration, device profile, policy, health, ack/retry, DLQ and
    command frames (agent doc).
13. IAM contracts: JWT claim set, roles/scopes, delegation, enrollment, MFA,
    session/revocation.
14. Broker-agnostic message envelope and stream/topic naming.
15. Trace/idempotency field definitions and golden fixtures (happy-path,
    duplicates, out-of-order, invalid, DLQ, cross-tenant, catch-up).

## 22. Open Items

None blocking drafting. The following remain open by design and must be settled
at Gate 2:

- **Status:** this document and all module architectures are `APPROVED - ALL PHASES`; Gate 2 is locked.
- **ADR reservation (resolved):** `ADR-0001`–`ADR-0016` are recorded; Console API
  ADRs use `ADR-0017`–`ADR-0021`; module-level ADRs use `ADR-0022`–`ADR-0025`.
  ADR files are authored at Gate 2.
- **Reference profiles:** the reference endpoint hardware and reference workload
  (NFR §5.10 item 10) must be documented before performance acceptance.
- **Numeric NFR baselines** beyond `PRF-*`, `REL-005`, `AVL-002`, `CST-001` and
  `OBS-*` remain product-owned configuration.

- **Reference profile/workload (resolved):** the reference endpoint hardware and
  reference workload are documented in `ADR-0031`; performance acceptance uses
  those values.
- **Gateway stack (resolved for MVP):** the FastAPI/Python gateway is retained;
  Next.js/Node.js is not used for backend ingestion (`ADR-0032`).

## 23. Gate 2 Status

This architecture is `APPROVED - ALL PHASES` with Gate 2 Approval recorded on 2026-11-18. Gate 2 is locked; `/contract` (Gate 3) is now unlocked.
