# MDR Backend Gateway Architecture

Version: 1.0
Status: APPROVED - ALL PHASES
Gate 2 Approval: 2026-11-18
Scope: Phase 1 Windows MVP backend, with Phase 2+ scale-out and multi-OS seams.
Gate 1 Reference: `docs/requirements/components/BKD_Backend_Requirements.md`
(`BKD-001` to `BKD-011`) and related component requirements, all
`APPROVED - ALL PHASES` on 2026-11-18.
Related: `docs/architecture/MDR_End_to_End_Architecture.md`,
`docs/architecture/AGT_Windows_Endpoint_Agent_Architecture.md`,
`docs/adr/ADR-0001` to `ADR-0011`.

## 1. Purpose and Audience

This document defines the backend gateway and processing architecture for the
MDR platform MVP. It fixes the service boundaries, data flows, persistence,
messaging, security and operational seams that all backend, frontend, RAG and
test components depend on. Detailed payloads and API schemas are owned by
`@mdr-contract`.

Audience: `@mdr-architect`, `@mdr-contract`, `@backend-engineer`,
`@frontend-engineer`, `@rag-*`, `@unit-test-engineer`,
`@integration-test-engineer`, `@cicd-engineer`.

## 2. Holistic Scope and Phased Boundaries

### 2.1 Phase 1 (Windows MVP)

- Single-host deployment (Docker Compose) with separately managed containers.
- Target 100 concurrently connected Windows endpoints.
- Agent-facing gateway terminating agent WSS; Silver validation; Gold OCSF
  normalization; five-stage detection/correlation; non-blocking MITRE RAG;
  deterministic risk scoring; incident building; Teams notifications; console
  REST + WebSocket APIs.
- PostgreSQL as the Gold system of record, Redis Streams and ephemeral state,
  blob archive for Bronze/Silver payloads.
- Multi-tenant logical isolation.

### 2.2 Phase 2+ (Future)

- Horizontal scale-out on Azure Container Apps or AKS; stateless workers.
- Kafka or Azure Event Hubs replacing Redis Streams per ADR-0007 thresholds.
- HA managed PostgreSQL/Redis; multi-OS agents and servers reusing the same
  Silver/Gold contracts.
- Additional telemetry sources, notification channels and model providers.

### 2.3 Seams Preserved

- OS-agnostic Gold OCSF processing with `os_type` metadata.
- Broker-agnostic `EventBus` abstraction.
- Repository/archive adapters for storage.
- Versioned Silver/Gold/policy schemas and pinned OCSF version.
- Collector-agnostic ingestion: the backend never assumes Windows-only fields.

## 3. System Context and External Boundaries

```mermaid
flowchart LR
  AG["Windows Endpoint Agents<br/>outbound WSS"] -->|"Silver JSON"| GW["Agent Gateway /<br/>Ingestion Service"]
  UI["Analyst Console<br/>React/TS"] -->|"REST + WebSocket"| API["Console API Gateway"]
  GW -->|"publish Silver"| BUS[("Event Bus<br/>Redis Streams")]
  BUS --> NRM["Normalization Worker"]
  NRM -->|"Gold OCSF"| BUS
  BUS --> DET["Router / Pattern /<br/>Correlation"]
  DET --> RSK["Risk Scorer"]
  RSK --> RAG["MITRE RAG<br/>non-blocking"]
  RAG --> INC["Incident Builder"]
  RSK --> INC
  INC --> NTF["Notification Service"]
  NTF -->|"webhook/API"| TEAMS["Microsoft Teams"]
  INC --> API
  API --> DB[("PostgreSQL<br/>Gold SoR + pgvector")]
  DET --> REDIS[("Redis<br/>state + cache")]
  GW --> BLOB[("Bronze/Silver archive")]
  GW --> DB
  API --> REDIS
  IDP["Identity / Enrollment<br/>provisioning"] -->|"tokens, RBAC"| API
```

External boundaries:

- **Endpoint agents:** inbound authenticated WSS from agents only; agents are
  outbound-only clients (`BKD-001`, `BKD-009`, ADR-0002).
- **Analyst console:** tenant-scoped REST and WebSocket push (ADR-0008).
- **Notification providers:** Teams MVP; Slack/email future.
- **MITRE RAG / LLM:** internal, optional and non-blocking; never authoritative.
- **Data plane:** PostgreSQL, Redis, blob archive (internal, not public).
- **Identity/enrollment provisioning:** out-of-band token issuance and RBAC.
- **Cloud/secret manager:** deployment and secret boundary.

## 4. Component Catalog and Boundaries

| Component | Responsibility | Must not own |
| :--- | :--- | :--- |
| Agent Gateway / Ingestion Service | Terminate agent WSS, authenticate agent token, validate Silver, dedupe, archive, publish to bus, ack after durable persist | Detection, OCSF mapping |
| Normalization Worker | Map Silver to Gold OCSF, build immutable envelope, record schema/mapping versions | Detection, scoring |
| Event Router/Validator | EventTemplate matching, unmapped event identification, PatternMap routing | Detection predicates |
| Pattern Engine | Stateless PatternTemplate evaluation; direct detections and correlation signals | Correlation state |
| Correlation Engine | Stateful windows/sequences/thresholds in Redis, completion policy | Rule authoring |
| MITRE RAG Service | Hybrid retrieval, rerank, evidence-grounded generation, citations | Detection, scoring authority |
| Risk Scorer | Deterministic Python+JSON scoring and explanations | LLM scoring |
| Incident Builder | Consolidate `DetectionFinding` into incidents, publish notifications | Re-run detection/correlation/RAG/scoring |
| Notification Service | Deliver Teams notifications by severity/status | Incident content authoring |
| Policy and Lifecycle Service | Policy versioning/distribution, agent activation/deactivation, credential revocation, enrollment | Telemetry processing |
| Command Dispatcher | Designed command dispatch/tracking; feature-gated off in MVP | Autonomous remediation |
| Console API Gateway | Tenant-scoped REST, WebSocket push, catch-up, RBAC | Detection/business logic |
| Health/Ops | `/healthz`, `/readyz`, `/metrics`, trace propagation | Durable audit |

**MVP agent control surface:** policy updates are the only backend-initiated
agent operational action; command dispatch remains deferred/feature-gated
(`ADR-0028`). Initial policy is loaded from a default deployment location into
the policy store before distribution; subsequent versions are managed by the
Policy/Lifecycle service and delivered over the authenticated agent connection
(`BKD-007`).

## 5. High-Level Data Flows

### 5.1 Registration and identity

```mermaid
sequenceDiagram
  participant AG as Endpoint Agent
  participant GW as Ingestion Service
  participant LC as Policy/Lifecycle
  participant DB as PostgreSQL
  AG->>GW: register (enrollment token, profile, GUIDs)
  GW->>LC: validate token, tenant ownership
  LC->>DB: create tenant/agent binding, profile
  LC-->>GW: agent_id, device_id, credentials, policy_version
  GW-->>AG: registration response
```

- One-time/limited-use enrollment tokens; rejected if invalid, expired, revoked
  or consumed (`BKD-001`).
- Backend generates server-scoped `agent_id`/`device_id`; credentials are
  agent-specific and tenant-bound (`BKD-002`).
- Device profile upsert is idempotent; re-registration reconciles by device
  identity, never duplicates (`BKD-003`).

### 5.2 Ingestion to Gold

```mermaid
sequenceDiagram
  participant AG as Endpoint Agent
  participant GW as Ingestion Service
  participant BLOB as Archive
  participant BUS as Event Bus
  participant NRM as Normalizer
  participant DB as PostgreSQL
  AG->>GW: telemetry_batch (Silver)
  GW->>GW: authenticate, validate Silver, dedupe
  GW->>BLOB: persist Bronze/Silver payload
  GW->>DB: persist Silver reference/trace
  GW->>BUS: publish validated Silver
  GW-->>AG: ack (accepted/rejected/retryable)
  BUS->>NRM: consume Silver
  NRM->>NRM: map to Gold OCSF, wrap envelope
  NRM->>DB: persist Gold event
  NRM->>BUS: publish Gold
```

- No Gold normalization begins before Silver validation succeeds (`NRM-010`).
- Invalid payloads are quarantined/recorded, never silently discarded.
- Duplicate payloads (event identity/idempotency) never create duplicate Gold
  events or detections.

### 5.3 Detection, enrichment, scoring, incident

```mermaid
sequenceDiagram
  participant BUS as Event Bus
  participant RT as Router/Pattern
  participant COR as Correlation
  participant RSK as Risk Scorer
  participant RAG as MITRE RAG
  participant INC as Incident Builder
  participant NTF as Notifications
  participant API as Console API
  BUS->>RT: Gold event
  RT->>RT: EventTemplate validate, PatternMap route
  RT->>COR: correlation signal (if configured)
  COR->>RSK: completed correlation -> DetectionFinding
  RT->>RSK: direct detection -> DetectionFinding
  RSK->>RAG: optional enrichment (non-blocking)
  RAG-->>RSK: evidence or timeout
  RSK->>INC: scored DetectionFinding
  INC->>NTF: incident
  INC->>API: real-time push
```

- Detection runs only on Gold events; `ocsf_event` is immutable, outputs live in
  `pipeline_context`.
- RAG timeout/outage never blocks detection or scoring.
- Incident Builder consumes the single `DetectionFinding` contract.

## 6. Messaging and Event Envelope

- **Abstraction:** all domain code depends on an `EventBus` interface; Redis
  Streams in the MVP, Kafka/Event Hubs in Phase 2+ (ADR-0007).
- **Redis Streams:** consumer groups per service (`cg.<service>`), bounded
  trimming (`MAXLEN ~`), `XAUTOCLAIM` recovery.
- **Envelope:** `message_id`, `idempotency_key`
  (`{tenant_id}:{event_id}:{stage}:{rule_version}`), `tenant_id`, `trace_id`,
  `partition_key`, `published_at`, `schema_version`, `attempt`, `payload`.
- **Delivery:** at-least-once; check idempotency before side effects; ack only
  after durable persistence/publication; exponential backoff + jitter;
  permanent errors to `<stream>.dlq`.
- **DLQ:** carries `dlq_id`, `failed_at`, `source_stream`, `consumer_group`,
  `failure_category`, `error_code`, `error_message`, `original_envelope`.
  Replay is admin-triggered and audited (recommendation #9).

## 7. Persistence Model

- **PostgreSQL (Gold SoR):** Gold OCSF events/summaries, `DetectionFinding`,
  incidents, investigation timelines, template/map configs, agent/tenant
  registry, immutable audit logs, pgvector RAG embeddings. `JSONB` for flexible
  attributes; typed indexed columns for `tenant_id`, `os_type`, `event_id`,
  `device_uid`, `class_uid`, `event_time`, `status`, `severity`.
- **Redis (ephemeral):** streams, idempotency keys, correlation windows, hot
  config cache, rate limits. Never the sole durable store for incidents, audit
  or archived telemetry.
- **Blob archive:** Bronze/Silver payloads referenced by `raw_ref`/
  `provenance_ref` for forensics and OCSF reprocessing. In the MVP the archive
  adapter may target the local filesystem (encrypted at rest, integrity-verified,
  bounded by configured disk budgets and retention); Phase 2+ moves to object
  storage behind the same adapter (`DAT-005`, `ADR-0027`).
- **Migrations:** versioned, forward-only; no auto-create DDL in production.
- **Time:** `TIMESTAMPTZ` UTC; distinguish `event_time`, `ingest_time`,
  processing timestamps.

## 8. Security Architecture

- **Agent authentication:** signed per-agent bearer tokens bound to tenant and
  device in the MVP; mTLS in Phase 2+ (ADR-0010). TLS 1.2+ with strict server
  certificate validation on the gateway. For the MVP the gateway may terminate
  TLS with a deployment-provided self-signed certificate; agents trust it via
  configured CA trust or SPKI pinning and never disable validation (`AGT-007`,
  `ADR-0026`).
- **Tenant isolation:** application-level scoping with `tenant_id` leading
  composite keys/indexes; PostgreSQL row-level security as defense-in-depth in
  Phase 2+ (ADR-0011).
- **Console APIs:** JWT RBAC (`analyst_read`, `analyst_write`, `rule_admin`,
  `tenant_admin`); `tenant_id` derived from verified claims, mismatches rejected.
- **WebSocket push:** short-lived JWT/ticket, tenant-scoped channels.
- **Untrusted input:** parameterized queries only; telemetry and retrieved
  documents treated as hostile; RAG chunks isolated as untrusted data.
- **Secrets:** environment/secret manager only; never hardcoded.
- **Audit:** immutable records with before/after hashes for incident and
  template/rule changes.

## 9. Observability

- Structured single-line JSON logs to stdout with `timestamp`, `level`,
  `service`, `env`, `tenant_id`, `trace_id`, `event_id`; redact secrets.
- W3C `traceparent`/`trace_id` propagated across HTTP and stream envelopes from
  ingestion to Incident Builder.
- Per-service `/healthz`, `/readyz`, `/metrics` scraped centrally (ADR-0007 /
  recommendation #10), covering stage throughput, latency histograms, consumer
  lag, retries, DLQ rates and active correlation windows.
- Operational telemetry kept separate from durable security/audit records.

## 10. Deployment Topology

- **Phase 1:** single host, Docker Compose; separate containers for gateway,
  normalizer, detection/correlation, risk, RAG, incident, notification, API,
  plus PostgreSQL, Redis and blob archive; config via environment variables;
  non-root containers.
- **Phase 2+:** stateless services scale horizontally behind a load balancer;
  managed HA PostgreSQL/Redis; Kafka/Event Hubs; centralized observability.

## 11. Component Technical Stack Matrix

| Component | Phase 1 MVP | Phase 2+ target |
| :--- | :--- | :--- |
| Agent Gateway/Ingestion | Python 3.12, FastAPI/Starlette WebSocket, async | Horizontal replicas behind LB |
| Normalization | Python 3.12, Pydantic v2, OCSF 1.3.0 pinned | OS-agnostic mappers |
| Router/Pattern | Python async workers | Kafka consumers |
| Correlation | Python async, Redis TTL + Lua atomic checks | Scaled consumers |
| MITRE RAG | Python, pgvector + PostgreSQL FTS, reranker, provider-abstracted LLM | Dedicated vector store |
| Risk Scorer | Python + versioned JSON configs | Same, scaled |
| Incident Builder | Python async | Scaled |
| Notification | Python, httpx (Teams webhook/Graph) | Slack/email connectors |
| Console API | FastAPI REST + WebSocket | Gateway + gateway auth |
| Policy/Lifecycle | Python async | Scaled |
| Broker | Redis Streams via `EventBus` adapter | Kafka / Azure Event Hubs |
| System of record | PostgreSQL 16 (JSONB, pgvector) | Managed HA PostgreSQL |
| Ephemeral state | Redis 7 | Redis Cluster / managed |
| Archive | Local/S3-compatible object store | Cloud object storage |
| Migrations | Alembic (forward-only) | Same |
| Observability | structlog, OpenTelemetry, Prometheus, pytest | Centralized stack |

## 12. Architectural Qualities

### 12.1 Extensibility
- OS-agnostic Gold processing; new OS via Silver mappers only.
- Broker, storage and archive adapters.
- Template/map configuration decoupled from engines.
- Versioned schemas and negotiated upgrades.

### 12.2 High Availability and Resilience
- Stateless workers with externalized Redis/DB state scale horizontally.
- At-least-once delivery, idempotency, DLQ, retry backoff, circuit breakers and
  degraded modes (detection continues without RAG).
- `XAUTOCLAIM` recovers stalled consumers; post-persist acknowledgements.
- Agent auto-reconnect with backoff; buffered telemetry resumes.

### 12.3 Resource Sustainability
- Batch persistence and bounded connection pools.
- TTL/retention policies for Redis, logs and archives.
- Right-sized MVP infrastructure; no unnecessary search/graph/service-mesh.
- Compression on ingestion and archive retention offloaded from the SoR.

## 13. Key Trade-Offs and Decisions (Confirmed)

| # | Decision | Choice | ADR / Source |
| :--- | :--- | :--- | :--- |
| 1 | Agent auth | Signed per-agent bearer tokens (mTLS Phase 2+) | ADR-0010 |
| 2 | Tenant isolation | App-level + leading keys (RLS later) | ADR-0011 |
| 3 | Ingestion connection | Dedicated ingestion service terminating WSS | This doc |
| 4 | Idempotency | Redis `SET NX EX` + DB unique backstop | This doc |
| 5 | Correlation state | Redis TTL keys + Lua atomic checks | This doc |
| 6 | Policy delivery | Retry while online, expire stale | This doc |
| 7 | Commands in MVP | Design + wire, feature-gated off | This doc |
| 8 | Clock drift | Backend detection only | This doc |
| 9 | DLQ replay | Admin-triggered with audit | This doc |
| 10 | Health surface | Per-service endpoints, central scrape | This doc |

Additional ADRs: `ADR-0006` (pgvector), `ADR-0007` (Redis→Kafka),
`ADR-0008` (console WS push), `ADR-0009` (PostgreSQL + blob).

## 14. Phase 1 Interface Handoff for @mdr-contract

1. Silver transport validation contract and quarantine reasons.
2. Gold event processing envelope (immutable `ocsf_event` + `pipeline_context`).
3. OCSF 1.3.0 mappings for Windows event classes and `unmapped` rules.
4. EventTemplate, PatternMap, PatternTemplate, CorrelationMap,
   CorrelationTemplate schemas.
5. `DetectionFinding` contract (`origin_type`, evidence refs, confidence).
6. Risk assessment schema (`detection_confidence`, `mitre_mapping_confidence`,
   `risk_score`, `severity`, `factors`).
7. RAG output schema (observations/interpretations/hypotheses/missing evidence,
   citations, model metadata).
8. Incident and investigation schemas.
9. Console REST/OpenAPI and WebSocket notification frames + catch-up contract.
10. Agent registration/profile/policy/health/ack/DLQ/command frame schemas.
11. Broker-agnostic message envelope and stream/topic naming.
12. Trace/idempotency field definitions and test fixtures.

## 15. Gate 2 Status

This architecture is `APPROVED - ALL PHASES` with Gate 2 Approval recorded on 2026-11-18. Gate 2 is locked; `/contract` (Gate 3) is now unlocked.
