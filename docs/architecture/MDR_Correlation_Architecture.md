# MDR Correlation Architecture (Pattern Signals -> Correlated DetectionFinding)

Version: 1.0
Status: APPROVED - ALL PHASES
Gate 2 Approval: 2026-11-18
Scope: Phase 1 Windows MVP correlation, with Phase 2+ multi-OS and scale-out seams.
Gate 1 Reference: `docs/requirements/components/COR_Correlation_Requirements.md`
(`COR-001` to `COR-006`), approved `APPROVED - ALL PHASES` on 2026-11-18; related
`DET-005`, `DET-008`, `DET-009`, `NRM-006`, `REL-004` to `REL-007`, `SCL-003`,
`AUD-001`.
Related: `docs/architecture/MDR_End_to_End_Architecture.md`,
`docs/architecture/MDR_Detection_Architecture.md`,
`docs/architecture/MDR_Normalization_Architecture.md`,
`docs/architecture/MDR_Backend_Gateway_Architecture.md`,
`docs/adr/ADR-0007`, `ADR-0009`, `ADR-0011`, `ADR-0012`.

## 1. Purpose and Audience

This document defines the stateful correlation capability that consumes
correlation signals routed from Pattern Templates and produces a unified
`DetectionFinding` with `origin_type: correlated_sequence`. It fixes the
correlation content model, state and durability, windowing and completion
policy, ordering, duplicate/replay handling, clock-drift tolerance and
cross-device grouping. The five-stage content overview and pattern evaluation
are defined in `MDR_Detection_Architecture.md`; this document elaborates the
correlation-specific design without redefining the pattern stage.

Audience: `@mdr-architect`, `@mdr-contract`, `@backend-engineer`,
`@unit-test-engineer`, `@integration-test-engineer`.

## 2. Holistic Scope and Phased Boundaries

### 2.1 Phase 1 (Windows MVP)

- Consume correlation signals routed only through Correlation Maps (`COR-005`);
  correlation never evaluates pattern predicates itself.
- Evaluate stateful Correlation Templates (`COR-006`): sequence (ordered and
  unordered), threshold within a window, time-window, ordering, duplicate and
  clock-drift conditions.
- Identify relationships between detection results for the same tenant and
  related entities (device, account, source) within configurable windows
  (`COR-001`); support cross-device correlation when the template permits.
- Maintain ongoing correlation state across interruptions and restarts, resume
  after recovery, and complete or expire activities per the template window
  (`COR-003`).
- Prevent duplicate or replayed matches from being counted more than once and
  emit exactly one result per satisfied activity (`COR-006` AC6/AC7).
- Generate structured correlation results (contributing detections, tenant and
  participating entities, time period, evidence) that feed risk scoring and
  incident building (`COR-004`).
- Record an audit entry when a window expires incomplete, including a window
  summary, for investigation of missed correlations.

### 2.2 Phase 2+ (Future)

- Additional correlation entities and richer cross-device scenarios.
- Horizontal scaling of correlation workers and sweepers; Kafka or Azure Event
  Hubs replaces Redis Streams per `ADR-0007`.
- New detection scenarios (`DET-011`) feed correlation through the same signal
  contract; optional audited re-detect job remains deferred.
- Dedicated state store may replace Redis-backed windows behind the same
  interface if scale criteria demand it.

### 2.3 Seams Preserved

- Correlation is OS-agnostic over Gold OCSF and detection signals; `os_type`
  remains metadata.
- Content is configuration, not code; new Correlation Maps/Templates require no
  application changes.
- Broker, state store, storage and archive are behind adapters.
- Cross-device and cross-entity correlation are driven by configurable
  `group_by_keys`, not hardcoded entity types.

## 3. System Context and External Boundaries

```mermaid
flowchart LR
  PE["Pattern Engine<br/>(Detection)"]
  CM["Correlation Map"]
  COR["Correlation Consumer"]
  CE["Correlation Evaluator<br/>(stateful)"]
  SW["Window Sweeper<br/>(completion/expiry)"]
  CFG[("Correlation Content Store<br/>PostgreSQL SoR + Redis cache")]
  REDIS[("Redis<br/>activities, deadlines, idempotency<br/>AOF")]
  DB[("PostgreSQL<br/>configs, results, findings, audit")]
  DLQ[("DLQ + quarantine")]
  DSB[("Event Bus<br/>DetectionFinding")]
  RSK["Risk Scorer<br/>(downstream)"]

  PE -->|"pattern match / correlation signal"| CM --> COR
  CFG -->|"maps, templates, versions"| COR
  COR --> CE
  CE <-->|"atomic activity state"| REDIS
  SW <-->|"due deadlines"| REDIS
  CE -->|"completed activity"| DB
  SW -->|"window_close result / expiry audit"| DB
  DB -->|"publish DetectionFinding"| DSB
  DSB --> RSK
  COR -.->|"permanent failure"| DLQ
  CE -.->|"permanent failure"| DLQ
```

External boundaries:

- **Pattern Engine / Correlation Map (upstream):** supplies pattern matches and
  correlation signals only through versioned Correlation Maps (`COR-005`).
  Correlation never sees raw Gold events or Silver.
- **Risk Scorer (downstream):** consumes the unified `DetectionFinding`; owns
  deterministic scoring. Correlation never computes risk.
- **Incident Builder (downstream of scoring):** consumes scored findings.
- **Correlation Content Store:** PostgreSQL is the system of record for
  Correlation Maps/Templates and the scenario catalog; Redis is a hot,
  version-keyed cache.
- **Redis:** activity state, window deadlines, idempotency and hot config cache,
  with AOF enabled.
- **PostgreSQL:** content configs, completed correlation results, findings,
  expiry audit and immutable audit.
- **DLQ / quarantine:** permanent correlation failures with authorized replay.
- **Window Sweeper:** finalizes `window_close` activities and expired incomplete
  windows; idempotent and restart-safe.

## 4. Component Catalog and Boundaries

| Component | Responsibility | Must not own |
| :--- | :--- | :--- |
| Correlation Consumer | Consume signals from `cg.correlation`, enforce idempotency and at-least-once, ack after durable persist/publish. | Pattern predicates, scoring |
| Correlation Content Cache | Hold versioned Correlation Maps/Templates and scenario references in PostgreSQL with a Redis hot cache; validate before activation; support rollback. | Correlation evaluation |
| Correlation Evaluator | Route signals to Correlation Templates, apply atomic state transitions for sequence/threshold/ordering/duplicate rules. | Detection predicates, content authoring |
| Window Sweeper | Finalize `window_close` activities and expire incomplete windows; write completion results and expiry audit. | Pattern evaluation, scoring |
| Result Publisher | Assemble the structured correlation result within the unified `DetectionFinding` and publish it. | Risk scoring, incident building |
| State/Durability Manager | Own Redis activity/deadline/idempotency layout, AOF settings and PostgreSQL persistence of completed results. | Business rules |
| Error/Quarantine Handler | Route permanent failures to DLQ plus a PostgreSQL quarantine record; retry transient failures with bounded backoff. | Business logic |
| Correlation Ops/Audit | Expose health/metrics; record content lifecycle, activation, replay and expiry as immutable audit. | Durable detection output |

Correlation must never own normalization, pattern evaluation, risk scoring,
incident building or MITRE retrieval.

## 5. High-Level Data Flows

### 5.1 Signal routing and correlation

```mermaid
sequenceDiagram
  participant PE as Pattern Engine
  participant CM as Correlation Map
  participant CC as Correlation Consumer
  participant CE as Correlation Evaluator
  participant R as Redis
  participant DB as PostgreSQL
  participant SW as Sweeper
  participant OB as Event Bus (Finding)

  PE->>CM: pattern match / correlation signal
  CM->>CC: eligible match -> Correlation Template(s)
  CC->>R: idempotency check (SET NX EX)
  CC->>CE: signal + template + group_by_keys
  CE->>R: Lua atomic update (dedup, count, sequence, deadline)
  alt immediate_on_threshold satisfied
    CE->>DB: persist completed correlation result
    CE->>OB: publish DetectionFinding
  else window_close / not yet satisfied
    CE->>R: keep activity until window end
    SW->>R: read due activities
    SW->>DB: persist result or expiry audit
    SW->>OB: publish DetectionFinding (if satisfied)
  end
  CC->>CC: ack after durable outcome
```

- **Signal input:** a correlation signal carries the contributing detection id,
  template id/version, `tenant_id`, `device_id`, entity attributes, `event_time`
  and trace fields. It is produced by the Pattern stage (`DET-009`).
- **Routing:** Correlation Maps route eligible matches only to the Correlation
  Templates they explicitly reference (`COR-005`); maps carry no evaluation
  logic.
- **Evaluation:** the evaluator performs one atomic state transition per signal
  via Redis Lua so concurrent signals for the same activity cannot lose updates
  or double-count.
- **Emission:** on completion the evaluator (or sweeper for `window_close`)
  persists the result and publishes one `DetectionFinding`.

### 5.2 Correlation lifecycle, completion and expiry

```mermaid
stateDiagram-v2
  [*] --> Open
  Open --> Accumulating: first signal
  Accumulating --> Accumulating: signal below threshold / partial sequence
  Accumulating --> Completed: threshold or full sequence satisfied
  Accumulating --> WindowClosing: window end reached
  WindowClosing --> Completed: conditions satisfied at window close
  WindowClosing --> Expired: conditions not satisfied
  Open --> Expired: window end with no signals
  Completed --> [*]
  Expired --> [*]
```

- **Completion policy** is configured per template:
  - `immediate_on_threshold`: complete and emit as soon as the threshold or full
    sequence is satisfied; the activity then closes for that group.
  - `window_close`: gather signals for the window and emit only at window end if
    conditions are satisfied.
- **Expiry:** an activity that reaches window end without satisfying its
  conditions is expired; a summary audit entry is written (tenant, template,
  group, count, first/last event time, reason). No finding is emitted.
- **Exactly-once per activity:** each satisfied activity emits exactly one
  result; duplicate inputs cannot produce a second result (`COR-006` AC7).

### 5.3 Ordering, duplicates and replay

- **Ordering:** the template declares ordered or unordered sequences. Ordered
  evaluation uses `event_time`, never arrival order; unordered evaluation uses
  set membership within the window (`COR-006` AC3/AC4).
- **Out-of-order arrivals:** a signal whose `event_time` falls within the window
  (minus drift tolerance) is accepted regardless of arrival order. A late signal
  for an already-closed activity is recorded as out-of-window and does not
  re-open or duplicate the result.
- **Late-event allowance:** each activity retains correlation state beyond the
  template window for a configurable late-event allowance. A signal that arrives
  after window end but before `window_end + late_event_allowance` and whose
  `event_time` falls within the original window is processed normally; an
  activity already completed is not re-emitted, and a late signal appends
  evidence to the existing finding/incident with an audit record (`COR-006`,
  `ADR-0030`). State is cleaned up per the retention/completion policy.
- **Duplicates and replay:** each contributing detection is deduplicated within
  an activity by detection id; the idempotency key includes `rule_version`. A
  replayed signal is suppressed and counted, never re-counted (`COR-006` AC6,
  `REL-004`).
- **Activity identity:** `activity_id` is derived deterministically from
  `tenant_id`, `template_id`, `template_version`, canonical `group_by_keys` and
  the window bucket, so retries and replays map to the same activity.

### 5.4 Clock drift

- Windows and ordering are evaluated on `event_time` in UTC (`COR-006` AC4,
  `NRM-006`).
- A configurable drift tolerance is applied; events within tolerance are
  correlated normally.
- Events beyond tolerance are flagged in processing context and still
  processed; the original `event_time` is never rewritten.
- Drift flags are recorded on the result for analyst visibility.

### 5.5 Failure, retry and DLQ handling

- **Per-activity isolation:** a failure in one activity never blocks unrelated
  activities or tenants.
- **Invalid content:** invalid or conflicting Correlation Maps/Templates are
  rejected at validation, logged and ignored; other content keeps operating
  (`COR-005`, `SEC-006`).
- **Transient failures:** bounded exponential backoff with jitter for Redis/DB
  errors; retries are idempotent via `activity_id` and detection dedup.
- **Permanent failures:** route to `<stream>.dlq` with failure metadata plus a
  PostgreSQL quarantine record; preserve the original signal (`REL-006`).
- **Recovery:** `XAUTOCLAIM` recovers stalled signals; ack only after a durable
  outcome; completed results are persisted to PostgreSQL before publish
  (`REL-004`).
- **Replay:** admin-triggered and audited; replay is idempotent and never
  duplicates findings (`REL-006`).

## 6. Correlation Content Model

### 6.1 Correlation Map (`COR-005`)

- Identifies the pattern matches eligible for correlation and routes them only
  to the explicitly referenced Correlation Templates.
- Contains no detection or correlation evaluation logic.
- Invalid, unsupported or conflicting maps are rejected and recorded.
- Versioned and changeable through configuration; traceability from pattern
  match to routed template is preserved (`COR-005` AC6).

### 6.2 Correlation Template (`COR-006`)

A Correlation Template declares at minimum:

- `template_id`, `version`, scenario reference and lifecycle status.
- `window` (duration) and `clock_drift_tolerance`.
- `group_by_keys` (which of tenant/device/account/source/custom entities form an
  activity).
- `completion_policy` (`immediate_on_threshold` | `window_close`).
- `condition` (ordered/unordered sequence or threshold) and duplicate policy.
- `allow_cross_device` and any additional correlation entities (`COR-001` AC3/4).

The template is independent of pattern evaluation and operates only on the
signals and matches routed to it (`COR-006` AC9).

### 6.3 Versioning, validation and activation

- Content is stored in PostgreSQL as the system of record with unique
  id/version; previous approved versions are retained (`DET-004` pattern reused).
- Validation before activation covers schema, field paths against pinned OCSF
  and the MDR model, supported operators and map references (`SEC-006`).
- Invalid content is rejected and recorded; an invalid scenario never prevents
  other scenarios from operating.
- Activation and rollback are controlled, audited changes; a version-keyed Redis
  cache is invalidated so workers never use a stale template.
- New correlation scenarios require no application code changes.

## 7. Correlation State Management

### 7.1 State model

An **activity** is the unit of correlation state for one
`(tenant, template, group_by_keys, window_bucket)`:

- status (`open`, `accumulating`, `window_closing`, `completed`, `expired`);
- `activity_id` (deterministic, see §5.3);
- window start/end and `last_event_time`;
- late-event deadline (`window_end + late_event_allowance`) and late-arrival count;
- ordered or counted contributions (sequence position / threshold counter);
- contributing detection ids (dedup set);
- participating entities and clock-drift flags;
- evaluation timestamps for traceability (`COR-003` AC5).

### 7.2 Redis layout and TTL

- Activity hash: `tenant:{tenant_id}:corr:{template_id}:{activity_id}`.
- Deadline index: sorted set keyed by window end, used by the sweeper to find
  due activities without scanning all keys.
- Idempotency keys: `tenant:{tenant_id}:idem:{idempotency_key}` with `SET NX EX`.
- TTL = window duration + clock-drift tolerance + late-event allowance + bounded
  slack; the sweeper finalizes before TTL removes a key. TTL is a safety net, not
  the expiry mechanism.
- The default late-event allowance is the maximum P2 reporting delay (10 minutes);
  templates may override it within approved bounds.
- Atomic transitions (dedup, increment, sequence check, deadline) run in Lua to
  prevent lost updates and double counting under concurrency.

### 7.3 Durability and recovery

- Redis AOF is enabled so active activities survive a process/host restart
  within the recovery objective.
- **Completed** results are persisted to PostgreSQL before publication and never
  rely on Redis as the sole durable store (`REL-005` RPO 15 min / RTO 30 min).
- On restart, the sweeper reconciles the deadline index so no due activity is
  lost and no completion is duplicated.
- Activity state is tenant-namespaced and never shared across tenants.

### 7.4 Expiry audit

- The sweeper finalizes each due activity exactly once.
- A completed `window_close` activity meeting its conditions emits a finding.
- An incomplete activity writes an immutable expiry audit record with a window
  summary (tenant, template id/version, group, count, first/last event time,
  reason) and emits no finding.
- Expiry audit is separate from operational telemetry (`OBS-003`, `AUD-001`).

## 8. Correlation Result and Finding Boundary

The structured correlation result (`COR-004`) is expressed through the single
`DetectionFinding` contract with `origin_type: correlated_sequence` (interface
level; concrete schema owned by Gate 3):

```json
{
  "finding_id": "...",
  "tenant_id": "...",
  "agent_ids": ["..."],
  "device_ids": ["..."],
  "event_ids": ["..."],
  "trace_id": "...",
  "idempotency_key": "{tenant_id}:{event_id}:correlation:{rule_version}",
  "origin_type": "correlated_sequence",
  "detection_confidence": 0.0,
  "severity": "...",
  "rule_refs": [
    { "stage": "correlation_map", "id": "...", "version": "..." },
    { "stage": "correlation_template", "id": "...", "version": "..." }
  ],
  "activity": {
    "activity_id": "...",
    "window_start": "UTC ISO-8601",
    "window_end": "UTC ISO-8601",
    "group_by": { "tenant_id": "...", "account": "...", "source": "..." },
    "entities": ["..."],
    "completion_policy": "immediate_on_threshold | window_close",
    "drift_flagged": false
  },
  "evidence_refs": ["contributing detection ids, Gold event ids, raw/silver refs"],
  "detected_at": "UTC ISO-8601",
  "pipeline_context": {}
}
```

- The result identifies related detections, tenant and participating entities,
  and the relevant time period with supporting evidence (`COR-004`).
- `detection_confidence` stays distinct from `risk_score` and
  `mitre_mapping_confidence`; correlation never populates authoritative risk.
- Findings carry `tenant_id`, `trace_id`, `partition_key` and `idempotency_key`
  in the standard envelope (`REL-007`).

## 9. Cross-Device Correlation

- `group_by_keys` is configurable per template (tenant, device, account, source
  or any documented combination) (`COR-001` AC3).
- When a template sets `allow_cross_device`, `device_id` is excluded from the
  grouping so related entities across devices map to one activity.
- `tenant_id` is always part of grouping; cross-tenant correlation is never
  allowed (`COR-001` AC7).
- Cross-device correlation preserves correlation correctness across retries,
  restarts and out-of-order delivery (`SCL-003`).
- Participating devices/agents are recorded on the result for investigation.

## 10. Time, Ordering and Clock Drift

- UTC everywhere; `event_time`, `ingest_time` and processing timestamps remain
  distinct; original `event_time` is never rewritten (`NRM-006`).
- Windows and ordered sequences use `event_time`; arrival order is never
  trusted.
- Clock-drift tolerance is configurable per template; beyond-tolerance events
  are flagged and still evaluated.
- Idempotency and detection dedup preserve correctness across retries and
  restarts (`REL-004`, `SCL-003`).

## 11. Security and Tenant Isolation

- Application-level tenant isolation with `tenant_id NOT NULL` leading composite
  keys/indexes in Redis and PostgreSQL (`ADR-0011`).
- Redis keys, streams and deadline indexes are tenant-namespaced; the consumer
  enforces tenant scope and rejects cross-tenant references.
- Parameterized queries only; signals and content are untrusted input.
- Content is declarative and schema-validated; no arbitrary code or unapproved
  regex execution (`SEC-006`).
- Secrets come from environment/secret manager; never hardcoded or logged.
- Content activation, rollback, replay, expiry audit and audit access are
  immutable audit records (`AUD-001`, `OBS-003`).

## 12. Observability

- Structured JSON logs with `timestamp`, `level`, `service`, `env`, `tenant_id`,
  `trace_id`, `event_id`, `activity_id`, template id/version; secrets redacted
  (`OBS-001`).
- W3C `traceparent`/`trace_id` propagated from signal consumption through
  finding publication (`REL-007`).
- `/healthz`, `/readyz`, `/metrics`: active activities, signals consumed,
  completions vs expiries, duplicate-suppressed count, late/out-of-window count,
  clock-drift flags, consumer lag, sweeper lag, DLQ rate (`OBS-001`, `OBS-002`).
- Operational telemetry is separate from durable audit and expiry records
  (`OBS-003`).

## 13. Deployment Topology

- **Phase 1:** correlation worker(s) and window sweeper on the single host
  consuming Redis Streams; Redis and PostgreSQL are the shared data plane; all
  configuration via environment variables; non-root containers.
- **Phase 2+:** stateless correlation replicas scale horizontally in the
  consumer group; the sweeper shards by tenant/template and remains idempotent;
  Kafka/Event Hubs replaces Redis Streams per `ADR-0007`.

## 14. Component Technical Stack Matrix

| Layer | Phase 1 MVP | Phase 2+ target |
| :--- | :--- | :--- |
| Runtime | Python 3.12, asyncio | Same |
| Framework | FastAPI service bootstrap, Pydantic v2 content models | Same |
| Broker | Redis Streams via `EventBus` adapter (`cg.correlation`) | Kafka / Azure Event Hubs |
| Content store | PostgreSQL 16 (versioned JSON configs), Redis hot cache | Managed HA PostgreSQL |
| Activity state | Redis 7 hashes + deadline sorted set + Lua, AOF | Redis Cluster / dedicated state store behind adapter |
| Durable results | PostgreSQL (correlation results, findings, expiry/audit) | Managed HA PostgreSQL |
| Idempotency | Redis `SET NX EX` + DB unique constraint | Same |
| Observability | structlog, OpenTelemetry, Prometheus | Centralized stack |
| Testing | pytest, controlled clock, golden sequence/threshold fixtures | Same, expanded scenarios |

## 15. Architectural Qualities

### 15.1 Extensibility
- New correlation scenarios and entities are configuration (`COR-001`,
  `COR-005`, `COR-006`); no code changes.
- Cross-device and cross-entity grouping via configurable `group_by_keys`.
- State store, broker and storage behind adapters; a dedicated state store can
  replace Redis in Phase 2+ without changing the evaluator interface.

### 15.2 High Availability and Resilience
- Stateless correlation consumers scale horizontally; state is externalized to
  Redis/PostgreSQL.
- At-least-once with idempotency and detection dedup prevents duplicate results
  across retries, restarts and replay (`COR-003`, `COR-006`, `REL-004`).
- Redis AOF plus PostgreSQL persistence of completed results meet the MVP
  recovery objective (`REL-005`).
- Per-activity isolation, invalid-content rejection, bounded retries, DLQ and
  quarantine keep one bad signal or template from stalling correlation.
- The sweeper reconciles deadlines on restart; exactly-once finalization avoids
  double completion.

### 15.3 Resource Sustainability
- Bounded batch sizes and connection pools.
- Version-keyed hot config cache avoids database reads per signal.
- TTL and sweeper finalization bound activity state growth.
- Right-sized workers; no unnecessary search/graph components.

## 16. Key Trade-Offs and Decisions (Confirmed)

| # | Decision | Choice | Source |
| :--- | :--- | :--- | :--- |
| 1 | Doc scope | Standalone correlation architecture, cross-referencing the Detection doc | This doc |
| 2 | State durability | Redis AOF + completed results persisted to PostgreSQL | `REL-005`, `ADR-0009` |
| 3 | Grouping | Configurable `group_by_keys` per template | `COR-001`, this doc |
| 4 | Completion policy | Configurable per template: immediate vs window-close | `COR-006` |
| 5 | Sequence ordering | Template declares ordered/unordered; order by `event_time` | `COR-006` AC3/4 |
| 6 | Duplicates/replay | Detection dedup + `activity_id` + idempotency incl `rule_version` | `COR-006` AC6/7, `REL-004` |
| 7 | Expiry | Sweeper finalizes once; incomplete windows write expiry audit | `COR-003`, `AUD-001` |
| 8 | Clock drift | Configurable tolerance, flag only, never rewrite `event_time` | `NRM-006` |
| 9 | Result emission | Exactly one result per satisfied activity | `COR-006` AC7 |
| 10 | Cross-device | Allowed when template sets `allow_cross_device`; tenant always grouped | `COR-001` |
| 11 | Broker | Redis Streams MVP, Kafka/Event Hubs Phase 2+ | `ADR-0007` |
| 12 | Tenant isolation | Application-level leading `tenant_id` keys; RLS later | `ADR-0011` |
| 13 | Reprocessing | Gold-only; detection/correlation not re-triggered | This doc |

## 17. Related Decisions (ADRs)

- `ADR-0007`: Redis Streams MVP with Kafka migration thresholds.
- `ADR-0009`: PostgreSQL + blob archive as the system of record.
- `ADR-0011`: Application-level tenant isolation.
- `ADR-0012`: OCSF schema versioning, rollout and reprocessing.
- `ADR-0022`: Correlation state durability. The decision
  is fixed in §7 and §16; an ADR can record it without changing this design.

## 18. Phase 1 Interface Handoff for @mdr-contract

1. Correlation Map schema (`COR-005`).
2. Correlation Template schema: window, `clock_drift_tolerance`,
   `group_by_keys`, `completion_policy`, ordered/unordered sequence, threshold,
   duplicate policy, `allow_cross_device` (`COR-006`).
3. Correlation signal input contract from the Pattern stage (`DET-009`).
4. Correlation result schema within the unified `DetectionFinding`
   (`origin_type: correlated_sequence`, `activity` block) (`COR-004`, `DET-005`).
5. Activity state schema: Redis key layout, TTL, deadline index,
   `activity_id` derivation.
6. Expiry audit record schema.
7. DLQ payload and PostgreSQL quarantine record schemas.
8. Idempotency key and trace field definitions.
9. Golden fixtures for sequence, threshold, cross-device, clock-drift,
   duplicate and out-of-order scenarios.
10. Risk assessment schema (downstream boundary; correlation must not populate
    it).

## 19. Open Items

None blocking Gate 2. `ADR-0011` and `ADR-0012` are to be approved in the same
Gate 2 as this document. Numeric NFR baselines (latency, RPO/RTO, retention,
cost) remain owned by the product owner and do not change the correlation
design.

## 20. Gate 2 Status

This architecture is `APPROVED - ALL PHASES` with Gate 2 Approval recorded on 2026-11-18. Gate 2 is locked; `/contract` (Gate 3) is now unlocked.
