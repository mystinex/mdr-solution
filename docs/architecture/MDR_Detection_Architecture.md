# MDR Detection Architecture (Gold -> DetectionFinding)

Version: 1.0
Status: APPROVED - ALL PHASES
Gate 2 Approval: 2026-11-18
Scope: Phase 1 Windows MVP detection, with Phase 2+ multi-OS and scale-out seams.
Gate 1 Reference: `docs/requirements/components/DET_Detection_Requirements.md`
(`DET-001` to `DET-011`), approved `APPROVED - ALL PHASES` on 2026-11-18; correlation
stage requirements `COR-004` to `COR-006`.
Related: `docs/architecture/MDR_End_to_End_Architecture.md`,
`docs/architecture/MDR_Normalization_Architecture.md`,
`docs/architecture/MDR_Backend_Gateway_Architecture.md`,
`docs/adr/ADR-0007`, `ADR-0009`, `ADR-0011`, `ADR-0012`.

## 1. Purpose and Audience

This document defines the detection and correlation capability that consumes
immutable Gold OCSF events and produces a single `DetectionFinding` contract. It
fixes the five-stage content model, component boundaries, routing, stateless
pattern evaluation, stateful correlation, failure handling and the handoff to
risk scoring. Detailed content schemas, operator registries and finding schemas
are owned by `@mdr-contract`.

Audience: `@mdr-architect`, `@mdr-contract`, `@backend-engineer`,
`@unit-test-engineer`, `@integration-test-engineer`.

## 2. Holistic Scope and Phased Boundaries

### 2.1 Phase 1 (Windows MVP)

- Apply detection only to Gold OCSF events that passed Event Template validation
  (`DET-001`, `DET-007`); never to Silver or unmapped-by-default events.
- Realize the canonical five-stage content model exactly:
  Event Template -> Pattern Map -> Pattern Template -> Correlation Map ->
  Correlation Template (`DET-007`..`DET-009`, `COR-005`, `COR-006`).
- Stateless Pattern Templates evaluate the immutable `ocsf_event` and emit a
  direct detection, a correlation signal, or both, independently of correlation
  availability (`DET-009`).
- Stateful Correlation Templates evaluate sequences, thresholds, time windows,
  ordering, duplicates and clock drift with `group_by_keys` and a completion
  policy (`COR-006`).
- Support the MVP security scenario catalog: malware, suspicious
  authentication/login, account and security-group changes, persistence,
  Windows Defender protection changes and Windows Security log clearing
  (`DET-006`, `DET-010`).
- Produce one unified `DetectionFinding` contract for `single_pattern` and
  `correlated_sequence` origins, keeping detection confidence distinct from risk
  score and MITRE mapping confidence (`DET-005`).
- Preserve traceability from event to detection content id and version
  (`DET-001`), and expose detection failures to operations without dropping
  valid events (`DET-007`, `REL-006`).
- Keep detection content versioned and changeable through configuration with no
  application code changes (`DET-004`, `MNT-001`, `SEC-006`).

### 2.2 Phase 2+ (Future)

- Future scenarios: unsigned/untrusted application installation and USB data
  transfer where telemetry supports it (`DET-011`).
- New OS event classes and families are absorbed through normalization mappers;
  detection remains OS-agnostic over OCSF (`os_type` metadata).
- Horizontal scaling of detection and correlation workers across a consumer
  group; Kafka or Azure Event Hubs replaces Redis Streams per `ADR-0007`.
- Optional audited "re-detect" job for cases where a mapping correction changes
  detection-relevant attributes (deferred; not MVP).

### 2.3 Seams Preserved

- OS-agnostic detection over pinned OCSF 1.3.0; `os_type` carried as metadata.
- Decoupled content types so new scenarios are configuration, not code.
- Broker-agnostic consumption/publication through the `EventBus` abstraction.
- Detection and correlation engines independent of storage and archive adapters.
- Versioned Event/Pattern/Correlation schemas with controlled activation.

## 3. System Context and External Boundaries

```mermaid
flowchart LR
  BUS[("Event Bus<br/>Gold OCSF")]
  RT["Event Router /<br/>Validator"]
  PM["Pattern Map"]
  PE["Pattern Engine<br/>(stateless)"]
  CM["Correlation Map"]
  CE["Correlation Engine<br/>(stateful)"]
  CFG[("Detection Content Store<br/>PostgreSQL SoR + Redis cache")]
  REDIS[("Redis<br/>windows, idempotency, hot cache")]
  DB[("PostgreSQL<br/>configs, findings, audit")]
  DLQ[("DLQ + quarantine")]
  DSB[("Event Bus<br/>DetectionFinding")]
  RSK["Risk Scorer<br/>(downstream)"]

  BUS -->|"Gold event"| RT
  RT -->|"validate + route"| PM --> PE
  RT -->|"explicitly identified unmapped"| PE
  CFG -->|"templates, maps, versions"| RT
  CFG --> PE
  CFG --> CE
  PE -->|"direct detection"| DB
  PE -->|"correlation signal"| CM --> CE
  CE <-->|"atomic window state"| REDIS
  CE -->|"completed correlation"| DB
  DB -->|"publish DetectionFinding"| DSB
  DSB --> RSK
  RT -.->|"permanent failure"| DLQ
  PE -.->|"permanent failure"| DLQ
  CE -.->|"permanent failure"| DLQ
```

External boundaries:

- **Normalization / Event Bus (upstream):** supplies immutable Gold OCSF events
  wrapped in the processing envelope. Detection never observes Silver and never
  re-normalizes (`MDR_Normalization_Architecture`).
- **Risk Scorer (downstream):** consumes the unified `DetectionFinding`; owns
  deterministic scoring. Detection never computes authoritative risk.
- **Incident Builder (downstream of scoring):** consumes scored findings; not a
  detection concern.
- **Detection Content Store:** PostgreSQL is the system of record for templates,
  maps, scenario catalog and audit; Redis is a hot, version-keyed cache.
- **Redis:** correlation windows, idempotency keys and hot config cache with AOF.
- **PostgreSQL:** content configs, completed correlation results, findings
  metadata and immutable audit.
- **DLQ / quarantine:** permanent detection failures with replay by authorized
  operators (`REL-006`).
- **MITRE RAG:** downstream of detection and non-blocking; owned by the RAG
  architecture, not this document.

## 4. Component Catalog and Boundaries

| Component | Responsibility | Must not own |
| :--- | :--- | :--- |
| Detection Consumer | Consume Gold from `cg.detection`, enforce idempotency and at-least-once, ack after durable persist/publish. | Content authoring, scoring |
| Event Router / Validator | Match Event Templates, validate event types and required attributes, identify explicitly unmapped events, route via Pattern Maps. | Pattern predicates, correlation state |
| Content Store / Cache | Hold versioned Event/Pattern/Correlation templates and maps in PostgreSQL with Redis hot cache; validate before activation; support rollback. | Detection evaluation |
| Pattern Engine | Stateless Pattern Template evaluation over the immutable `ocsf_event`; emit direct detection, correlation signal, or both. | Correlation state, scoring |
| Correlation Engine | Stateful sequence/threshold/window/ordering/duplicate/clock-drift evaluation per Correlation Template with `group_by_keys` and completion policy. | Detection predicates, content authoring |
| Finding Publisher | Assemble and persist the unified `DetectionFinding` and publish it to the bus. | Risk scoring, incident building |
| Error/Quarantine Handler | Route permanent failures to DLQ plus a PostgreSQL quarantine record; retry transient failures with bounded backoff. | Business logic |
| Detection Ops / Audit | Expose failure metrics/health; record content lifecycle, activation, rollback and replay as immutable audit. | Durable detection output |

Detection must never own normalization, risk scoring, incident building or MITRE
retrieval.

## 5. High-Level Data Flows

### 5.1 Five-stage detection flow

```mermaid
sequenceDiagram
  participant BUS as Event Bus (Gold)
  participant DC as Detection Consumer
  participant RT as Event Router/Validator
  participant PM as Pattern Map
  participant PE as Pattern Engine
  participant CM as Correlation Map
  participant CE as Correlation Engine
  participant FP as Finding Publisher
  participant DB as PostgreSQL
  participant OBUS as Event Bus (Finding)

  BUS->>DC: Gold event
  DC->>DC: idempotency check (Redis + DB)
  DC->>RT: validated envelope + ocsf_event
  RT->>RT: Event Template validate (type + required attrs)
  RT->>PM: resolved Event Template
  PM->>PE: Pattern Templates to evaluate
  PE->>PE: stateless predicates on ocsf_event
  PE->>FP: direct detection (if any)
  PE->>CM: correlation signal (if any)
  CM->>CE: Correlation Template(s)
  CE->>CE: atomic window/sequence/threshold check
  CE->>FP: completed correlation -> DetectionFinding
  FP->>DB: persist finding + evidence refs
  FP->>OBUS: publish DetectionFinding
  DC->>BUS: ack after durable persist/publish
```

- **Stage 1 Event Template** validates incoming Gold types and required
  attributes for mapped and explicitly identified unmapped events; contains no
  routing or detection logic (`DET-007`).
- **Stage 2 Pattern Map** routes validated event types only to the Pattern
  Templates it explicitly references (`DET-008`).
- **Stage 3 Pattern Template** evaluates only the current event and configured
  conditions; multiple templates may match one event; output states whether it
  emitted a direct detection, a correlation signal, or both (`DET-009`).
- **Stage 4 Correlation Map** routes pattern matches only to referenced
  Correlation Templates (`COR-005`).
- **Stage 5 Correlation Template** evaluates stateful rules and, on completion,
  emits a `correlated_sequence` finding (`COR-006`).

### 5.2 Correlation completion policy

```mermaid
stateDiagram-v2
  [*] --> Open
  Open --> Accumulating: correlation signal
  Accumulating --> Accumulating: more signals / threshold not met
  Accumulating --> Completed: threshold or all-conditions satisfied
  Open --> Expired: window elapsed
  Accumulating --> Expired: window elapsed without completion
  Completed --> [*]
  Expired --> [*]
```

Completion policy is configured per Correlation Template:

- **immediate_on_threshold:** emit as soon as threshold/conditions are satisfied;
  the window then closes for the matched `group_by_keys`.
- **window_close:** emit only when the configured window elapses, using the
  events gathered within the window.

Both policies apply clock-drift tolerance (see §10). A duplicate or replayed
signal never changes an already-determined outcome (`REL-004`).

### 5.3 Failure, retry and DLQ handling

- **Per-event isolation:** a failing event or template never blocks unrelated
  valid events (`DET-001`, `DET-007`).
- **Invalid content:** an invalid or unsupported Event/Pattern/Correlation
  template or map is rejected at validation, logged and ignored; other content
  continues to operate (`DET-007`, `DET-008`, `SEC-006`).
- **Transient failures:** bounded exponential backoff with jitter; retry only
  eligible transient errors; prevent uncontrolled retry loops (`NRM-008`
  pattern reused for detection).
- **Permanent failures:** route to `<stream>.dlq` with failure metadata plus a
  PostgreSQL quarantine record; preserve the original envelope (`REL-006`).
- **Recovery:** Redis consumer-group `XAUTOCLAIM` recovers stalled messages; ack
  only after durable persistence/publication (`REL-004`, `ADR-0007`).
- **Replay:** admin-triggered and audited; replay is idempotent and never creates
  duplicate detections (`REL-006`).

### 5.4 Unmapped event handling

- Only events *explicitly identified* as unmapped by normalization are eligible
  for detection where configured (`NRM-004` AC8, `DET-001`).
- Event Templates declare whether they support unmapped events and which source
  attributes are required; detection matches on the unmapped marker plus
  declared source attributes.
- Unmapped events that no template declares are not silently dropped by the
  backend; they remain preserved and archived by normalization and are simply
  not evaluated by detection.
- See `MDR_Normalization_Architecture` for how `mapping_status`/`unmapped_reason`
  and `raw_ref`/`silver_ref` are produced.

### 5.5 Clock drift handling

- Correlation uses `event_time` in UTC and tolerates drift within a configurable
  threshold (`NRM-006`).
- Beyond the threshold, the event is flagged for investigation and still
  processed; the original `event_time` is never rewritten.
- Duplicate and out-of-order delivery are handled by Correlation Template rules
  and idempotency keys, not by trust in arrival order (`SCL-003`, `REL-004`).

## 6. Detection Content Model and Management

### 6.1 Five decoupled configuration types

The only canonical content model is five separated configuration types, each
versioned and validated independently:

1. **Event Template** (`DET-007`): supported event types and required attributes.
2. **Pattern Map** (`DET-008`): Event Template -> Pattern Template routing only.
3. **Pattern Template** (`DET-009`): stateless predicates; direct detection,
   correlation signal, or both.
4. **Correlation Map** (`COR-005`): pattern matches -> Correlation Template only.
5. **Correlation Template** (`COR-006`): stateful sequence/threshold/window/
   ordering/duplicate/clock-drift rules with `group_by_keys` and completion
   policy.

No stage embeds another stage's logic; where a scenario touches several stages
it references each stage by id and version.

### 6.2 Versioning, validation and activation

- Content is stored in PostgreSQL as the system of record with a unique
  identifier and version per definition; previous approved versions are
  retained for traceability and recovery (`DET-004`).
- Content is validated before activation: schema, field paths against pinned
  OCSF and the MDR event model, and only supported/documented operators
  (`SEC-006`).
- Invalid content is rejected and recorded; an invalid scenario never prevents
  other scenarios from operating (`DET-010`).
- Activation and rollback are controlled, audited changes; a hot, version-keyed
  Redis cache is invalidated on activation/rollback so workers never evaluate a
  stale version.
- For the MVP, detection content is importable and exportable as versioned
  bundles through authorized interfaces, supporting GitOps-style authoring while
  PostgreSQL remains the system of record (`DET-004`, `ADR-0029`).
- New scenarios require no application code changes (`DET-004`, `MNT-001`).

### 6.3 Scenario catalog (DET-010 / DET-011)

- The MVP catalog covers malware, suspicious authentication, account and
  security-group changes, persistence, Defender protection changes and Security
  log clearing.
- Each scenario records a unique id, version, severity, required event types,
  references to its Event/Pattern/Correlation definitions, MITRE ATT&CK mapping,
  ownership and lifecycle status (draft/testing/production/deprecated).
- Future scenarios (unsigned/untrusted application installation, USB data
  transfer) follow the same catalog structure when introduced (`DET-011`).

## 7. Unmapped Event Detection

- Normalization emits a `mapping_status`/unmapped marker, `unmapped_reason` and
  provenance references for events it cannot map (`NRM-004`).
- Detection is opt-in per Event Template: a template declares support for an
  unmapped source and the source attributes detection may read.
- Detection evaluations over unmapped events follow the same Pattern/Correlation
  stages and the same `DetectionFinding` contract; the finding records that the
  source event was unmapped.
- Detection never invents OCSF fields for unmapped events and never treats the
  absence of a mapping as a detection signal by itself.

## 8. DetectionFinding Interface Boundary

The unified `DetectionFinding` contract is consumed identically whether it
originates from a single Pattern Template or a completed Correlation Template
(`DET-005`). Interface-level shape (concrete schema is owned by Gate 3):

```json
{
  "finding_id": "...",
  "tenant_id": "...",
  "agent_id": "...",
  "device_id": "...",
  "event_ids": ["..."],
  "trace_id": "...",
  "idempotency_key": "{tenant_id}:{event_id}:detection:{rule_version}",
  "origin_type": "single_pattern | correlated_sequence",
  "detection_confidence": 0.0,
  "severity": "...",
  "rule_refs": [
    { "stage": "event_template", "id": "...", "version": "..." },
    { "stage": "pattern_template", "id": "...", "version": "..." },
    { "stage": "correlation_template", "id": "...", "version": "..." }
  ],
  "evidence_refs": ["Gold event ids, raw_ref/silver_ref, matched attributes"],
  "detected_at": "UTC ISO-8601",
  "pipeline_context": {}
}
```

- `detection_confidence` is distinct from `risk_score` and
  `mitre_mapping_confidence`; detection must not populate authoritative risk
  (`DET-005`, `RSK-*`).
- Evidence references must allow the finding to be traced back to raw and
  normalized events (`AUD-001`).
- Findings are published in the standard processing envelope with `tenant_id`,
  `trace_id`, `partition_key` and `idempotency_key` (`REL-007`).

## 9. Messaging, State and Idempotency

- **Consumption:** Redis Streams consumer group `cg.detection`, at-least-once;
  `XAUTOCLAIM` recovers stalled messages; bounded trimming (`MAXLEN ~`)
  (`ADR-0007`).
- **Envelope:** the shared processing envelope (`message_id`, `idempotency_key`,
  `tenant_id`, `trace_id`, `partition_key`, `published_at`, `schema_version`,
  `attempt`, `payload`).
- **Idempotency:** hot path `SET NX EX` in Redis plus a durable PostgreSQL unique
  constraint on `(tenant_id, event_id, stage, rule_version)` as backstop
  (`REL-004`, `REL-007`).
- **Correlation windows:** Redis keys namespaced `tenant:{tenant_id}:corr:` with
  TTL = window + slack; atomic checks via Lua to prevent lost updates under
  concurrency.
- **Durability:** Redis AOF is enabled so active correlation windows survive a
  process/host restart within the recovery objective; **completed** correlation
  results and findings are persisted to PostgreSQL and never rely on Redis as
  the sole durable store (`REL-005` RPO 15 min / RTO 30 min).
- **Ordering:** no global ordering is required across tenants or devices;
  correlation correctness is per `(tenant_id, group_by_keys)` (`SCL-003`).
- **DLQ:** `<stream>.dlq` carries `dlq_id`, `failed_at`, `source_stream`,
  `consumer_group`, `failure_category`, `error_code`, `error_message`,
  `original_envelope`; plus a PostgreSQL quarantine record with a DAT-aligned
  retention (default 90 days, admin purge) (`REL-006`, `DAT-*`).

## 10. Time and Clock Drift

- Use UTC everywhere; never rewrite the original `event_time` (`NRM-006`).
- Keep `event_time`, `ingest_time` and processing timestamps distinct; detection
  records its own evaluation timestamps in `pipeline_context`.
- A configurable drift threshold governs correlation tolerance; drift beyond the
  threshold is flagged, not silently corrected.
- Duplicate and out-of-order events are handled by Correlation Template rules
  and idempotency, preserving correlation correctness across retries and
  restarts (`SCL-003`, `REL-004`).

## 11. Security and Tenant Isolation

- Application-level tenant isolation with `tenant_id NOT NULL` leading composite
  keys/indexes across content, findings, state and audit (`ADR-0011`).
- Redis keys and streams are tenant-namespaced; the consumer enforces tenant
  scope and rejects cross-tenant references.
- Parameterized queries only; telemetry and content are untrusted input.
- Content is declarative and schema-validated; no stage executes arbitrary code
  or untrusted regular expressions outside the approved operator registry
  (`SEC-006`).
- Secrets come from environment/secret manager; never hardcoded or logged.
- Content activation, rollback, DLQ replay and audit access are recorded as
  immutable audit (`AUD-001`, `OBS-003`).

## 12. Observability

- Structured single-line JSON logs to stdout with `timestamp`, `level`,
  `service`, `env`, `tenant_id`, `trace_id`, `event_id`, matched content ids and
  versions; secrets are redacted (`OBS-001`).
- W3C `traceparent`/`trace_id` propagated from Gold consumption through finding
  publication (`REL-007`).
- `/healthz`, `/readyz`, `/metrics`: detection throughput, Event Template
  validation failures, pattern match rate, correlation window depth, completion
  and expiry counts, consumer lag, retry counts, DLQ rate and active content
  versions (`OBS-001`, `OBS-002`).
- Operational telemetry is kept separate from durable security/audit records
  (`OBS-003`).

## 13. Deployment Topology

- **Phase 1:** separate detection/correlation container(s) on the single host,
  consuming Redis Streams; PostgreSQL and Redis are the shared data plane; all
  configuration via environment variables; non-root containers.
- **Phase 2+:** stateless detection and correlation replicas scale horizontally
  in the consumer group independent of normalization and scoring (`SCL-005`);
  Kafka/Event Hubs replaces Redis Streams per `ADR-0007`.

## 14. Component Technical Stack Matrix

| Layer | Phase 1 MVP | Phase 2+ target |
| :--- | :--- | :--- |
| Runtime | Python 3.12, asyncio | Same |
| Framework | FastAPI service bootstrap, Pydantic v2 content models | Same |
| Broker | Redis Streams via `EventBus` adapter (`cg.detection`) | Kafka / Azure Event Hubs |
| Content store | PostgreSQL 16 (versioned JSON configs), Redis hot cache | Managed HA PostgreSQL |
| Correlation state | Redis 7 TTL keys + Lua atomic checks, AOF durability | Redis Cluster / managed |
| Durable results | PostgreSQL (completed correlations, findings, audit) | Managed HA PostgreSQL |
| Idempotency | Redis `SET NX EX` + DB unique constraint | Same |
| Observability | structlog, OpenTelemetry, Prometheus | Centralized stack |
| Testing | pytest, golden OCSF + scenario fixtures (DET-010) | Same, expanded scenarios/OS |

## 15. Architectural Qualities

### 15.1 Extensibility
- Five decoupled content types; new scenarios and future scenarios (`DET-011`)
  are configuration only (`MNT-001`).
- Detection is OS-agnostic over OCSF; new OS event classes arrive via
  normalization mappers, not detection code.
- Broker, storage and archive behind adapters.

### 15.2 High Availability and Resilience
- Stateless detection/pattern workers scale horizontally; state externalized to
  Redis/PostgreSQL (`SCL-005`).
- At-least-once with idempotency prevents duplicate findings across retries,
  restarts and replay (`REL-004`).
- Per-event isolation, invalid-content rejection, bounded retries, DLQ and
  quarantine prevent one bad event or template from stalling the pipeline
  (`DET-001`, `REL-006`).
- Redis AOF plus PostgreSQL persistence of completed results meet the MVP
  recovery objective (`REL-005`).
- Degraded mode: detection continues even if content cache or RAG is
  unavailable; correlation degrades to explicit observation if its state store
  is unavailable rather than dropping events.

### 15.3 Resource Sustainability
- Bounded consumer batch sizes and connection pools.
- Redis version-keyed hot config cache avoids database hits per event.
- TTL on correlation windows and quarantine retention bound state growth.
- Right-sized MVP workers; no unnecessary search/graph components.

## 16. Key Trade-Offs and Decisions (Confirmed)

| # | Decision | Choice | Source |
| :--- | :--- | :--- | :--- |
| 1 | Content model | Five decoupled configuration types | `DET-007`..`DET-009`, `COR-005`, `COR-006` |
| 2 | Detection placement | Separate stateless worker, `cg.detection` | This doc, `SCL-005` |
| 3 | Correlation state | Redis TTL + Lua atomic checks with AOF | This doc, `REL-005` |
| 4 | Durable results | Completed correlations/findings persisted to PostgreSQL | `ADR-0009`, `REL-005` |
| 5 | Content evaluation | Declarative JSON + validated operator registry | `SEC-006`, `MNT-001` |
| 6 | Completion policy | Configurable per template (immediate/window-close) | `COR-006` |
| 7 | Idempotency | Redis + DB backstop, key includes `rule_version` | `REL-004`, `REL-007` |
| 8 | Unmapped detection | Only explicitly identified unmapped, opt-in per template | `NRM-004` AC8, `DET-001` |
| 9 | Clock drift | Configurable tolerance, flag only, never rewrite | `NRM-006` |
| 10 | Reprocessing | Gold-only; detection not re-triggered by reprocessing | This doc |
| 11 | Future re-detect | Optional audited job deferred to Phase 2+ | This doc |
| 12 | Broker | Redis Streams MVP, Kafka/Event Hubs Phase 2+ | `ADR-0007` |
| 13 | Tenant isolation | Application-level with leading `tenant_id` keys; RLS later | `ADR-0011` |

## 17. Related Decisions (ADRs)

- `ADR-0007`: Redis Streams MVP with Kafka migration thresholds.
- `ADR-0009`: PostgreSQL + blob archive as the system of record.
- `ADR-0011`: Application-level tenant isolation.
- `ADR-0012`: OCSF schema versioning, rollout and reprocessing.
- `ADR-0022`: Correlation state durability. The decision
  is fixed in §9 and §16; an ADR can record it without changing this design.

## 18. Phase 1 Interface Handoff for @mdr-contract

1. Unified `DetectionFinding` contract (`origin_type`, evidence refs, detection
   confidence, rule stage/id/version references).
2. EventTemplate, PatternMap, PatternTemplate, CorrelationMap and
   CorrelationTemplate schemas, including operator registry.
3. Gold envelope consumption contract (immutable `ocsf_event` +
   `pipeline_context`, unmapped marker and provenance refs).
4. Correlation window state schema (Redis key layout, TTL, `group_by_keys`,
   completion policy).
5. Idempotency key and trace field definitions.
6. DLQ payload and PostgreSQL quarantine record schemas for detection failures.
7. Detection content validation error schema.
8. Golden Silver -> Gold -> `DetectionFinding` fixtures for each `DET-010` MVP
   scenario.
9. Risk assessment schema (downstream boundary; detection must not populate it).
10. MITRE RAG output schema (downstream boundary; non-blocking).

## 19. Open Items

None blocking Gate 2. `ADR-0011` and `ADR-0012` are to be approved in the same
Gate 2 as this document. Numeric NFR baselines (latency, RPO/RTO, retention,
cost) remain owned by the product owner and do not change the detection design.

## 20. Gate 2 Status

This architecture is `APPROVED - ALL PHASES` with Gate 2 Approval recorded on 2026-11-18. Gate 2 is locked; `/contract` (Gate 3) is now unlocked.
