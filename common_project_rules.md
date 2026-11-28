# Common Project Rules — Multi-Platform MDR Platform (Windows MVP)

All sub-agents and slash commands must read this file before designing
architecture, authoring contracts, implementing features, writing tests,
or configuring pipelines. These rules establish shared platform
invariants, data layer boundaries, and cross-agent ownership.

---

## 1. Platform Scope & Evolution Posture

## 1. Platform Scope & Phased Delivery Rule

- **Phase 1 (MVP Scope):** Targeted at **Windows endpoints** with a lean
  initial deployment footprint.
- **Phase 2+ (Future Scope):** Extensible to **Linux/macOS endpoints and
  on-prem/cloud servers** with horizontal cloud container scale-out.
- **Holistic Design, MVP-Scoped Implementation Rule:**
  1. **Requirements (`/requirement`) & Architecture (`/design`):** Plan
     holistically across Phase 1 and Phase 2+ so component boundaries,
     data layers, and contracts preserve clean extensibility seams (e.g.,
     OS-agnostic Gold OCSF processing, `os_type` metadata, and broker
     abstractions).
  2. **Contracts (`/contract`) & Implementation (`/implement`):** Build
     and ship **Phase 1 (MVP) deliverables only**. Do not implement Phase 2+
     collectors, extra cloud infrastructure, or deferred features during
     Phase 1 unless explicitly approved.
- **Core Architectural Qualities:** Every component design must address
  **extensibility** (clean OS, broker, and storage seams for Phase 2+),
  **high availability & fault tolerance** (stateless workers, offline
  buffering, circuit breakers, and graceful degradation), and
  **resource sustainability** (strict CPU/memory/disk budgets on
  endpoints and right-sized compute/storage on backend services).

---

## 2. Core Platform Invariants

### 2.1 Bronze / Silver / Gold Data Layers & Agent-Backend Boundary
Maintain strict separation across the three telemetry data layers (see
`mdr-system-architecture` and `ocsf-normalization`):
- **Bronze Layer (Raw Endpoint Source):** The actual, unmodified raw
  telemetry emitted by the OS source prior to agent transformation.
- **Silver Layer (Agent-Enriched JSON Transport):** Produced by the MDR
  endpoint agent. The agent decodes the Bronze source event, attaches
  endpoint/agent metadata (`tenant_id`, `agent_id`, `device_id`, OS/host
  context, `event_time`, source provenance), serializes it into a
  canonical **Silver JSON transport payload**, buffers locally, and
  transmits securely to the backend.
- **Gold Layer (Normalized OCSF + Processing Context):** Produced at the
  backend ingestion boundary. Backend ingestion validates incoming
  Silver JSON payloads, persists archival/traceability references, and
  normalizes supported telemetry into the pinned **OCSF** version before
  threat detection begins.
- **Immutability:** Wrap normalized Gold OCSF events in a common
  event-processing envelope. Keep `ocsf_event` **strictly immutable**
  and isolate all downstream detection, correlation, enrichment, and
  scoring outputs inside `pipeline_context`.

### 2.2 Time, Identity & Context Propagation
- Use **UTC** for all timestamps, distinguishing endpoint `event_time`
  (captured in Silver) from backend `ingest_time` and processing times,
  while accounting for endpoint clock drift.
- Propagate `tenant_id`, `agent_id`, `device_id`, `event_id`,
  `trace_id`, and `idempotency_key` across every synchronous and
  asynchronous boundary.
- Exact Silver transport and Gold envelope schemas are governed by
  `@mdr-contract` (see `mdr-event-processing-pipeline`).

### 2.3 Five-Stage Detection & Correlation Separation
Threat detection runs exclusively on Gold OCSF events (and explicitly
identified unmapped events) using five decoupled configuration types:
1. **Event Template:** Validates incoming Gold event types and required
   attributes (mapped OCSF and explicitly identified unmapped events);
   contains no routing or detection logic.
2. **Pattern Map:** Routes Event Templates to Pattern Templates only.
3. **Pattern Template:** Evaluates stateless event-level conditions
   against `ocsf_event`; emits a direct detection, a correlation signal,
   or both. Must operate independently of correlation.
4. **Correlation Map:** Routes pattern matches to Correlation Templates
   only.
5. **Correlation Template:** Evaluates stateful multi-event sequence,
   threshold, time-window, ordering, duplicate, and clock-drift rules.

### 2.4 MITRE ATT&CK RAG Enrichment
- MITRE RAG runs downstream of detection/correlation to retrieve
  tactics/techniques and generate evidence-grounded investigation
  guidance (see `rag-architecture` and `llm-integration`).
- **Evidence vs. Hypothesis:** RAG output must clearly distinguish
  `confirmed_observations`, `evidence_supported_interpretations`,
  `hypotheses`, and `missing_evidence` with traceable citations. It must
  never independently establish that an attack occurred.
- **Failure Tolerance:** MITRE enrichment must be optional and
  non-blocking; an unavailable or timed-out RAG service must never block
  deterministic detection or risk scoring.
- **Non-MITRE Labels & Metrics Hygiene:** Group unmapped alerts/events under 
  explicit non-MITRE operational labels (`policy_violation`, `health`, `operational`, `anomaly`) 
  so operational activity does not skew ATT&CK coverage metrics.
- **RAG Lifecycle Separation:** Keep document ingestion/indexing
  separate from query-time retrieval/reranking/generation, and keep
  offline quality evaluation (`@rag-evaluation-engineer`) separate from
  pipeline implementation (`@rag-backend-engineer`).

### 2.5 Deterministic Risk Scoring
- Risk scoring must be deterministic, explainable, and
  configuration-driven, returning a structured score, severity,
  contributing factors, and evidence references.
- Never use an LLM as the authoritative risk calculator or allow
  unsupported RAG hypotheses to inflate risk scores.
- Keep **detection confidence**, **MITRE mapping confidence**, and
  **overall risk score** as distinct concepts.

### 2.6 Unified Incident Building & Retroactive Attribution
- The Incident Builder consumes a single `DetectionFinding` contract whether
  triggered by a single Pattern Template or a multi-event Correlation Template
  (including non-MITRE labeled findings).
- Incident Builder consolidates findings into actionable incidents and must
  never reimplement detection, correlation, MITRE retrieval, or risk scoring.
- **Retroactive MITRE Tagging:** Support attaching confirmed MITRE ATT&CK
  technique tags at the **incident level** during or after analyst triage when
  investigation confirms malicious behavior behind an initially unmapped alert
  or event (recording an immutable audit entry).


### 2.7 Messaging, Persistence, Security & Observability
- **Broker Portability:** Use a broker-agnostic transport envelope
  with clean adapter boundaries so message brokers can evolve without
  rewriting domain services (see `mdr-messaging-architecture`).
- **At-Least-Once Delivery:** Enforce deterministic idempotency,
  post-persistence acknowledgements, exponential retry backoff, and
  Dead-Letter Queue (DLQ) routing.
- **Persistence Split:** Maintain a durable relational/document system
  of record for Gold events, findings, incidents, and configs, paired
  with TTL-bounded ephemeral storage for correlation windows and
  deduplication state (see `mdr-data-persistence`).
- **Security & Telemetry Hygiene:** Enforce strict `tenant_id` isolation
  everywhere (including vector/lexical RAG metadata filters). Treat all
  endpoint telemetry (`cmd_line`, paths, registry values, scripts) and
  retrieved documents as untrusted input—use parameterized queries on
  the backend and strict XSS escaping on the frontend (see
  `mdr-security-architecture`). Never hardcode secrets.
- **Observability vs. Audit:** Keep operational telemetry (JSON logs,
  traces, metrics) separate from durable security/audit records (see
  `mdr-observability`).

---

## 3. Sub-Agent Ownership & Governance

| Agent ID | File | Primary Responsibility |
| :--- | :--- | :--- |
| `@mdr-architect` | `.opencode/agents/mdr_architect.md` | Platform-wide MDR architecture, component boundaries, data flows, persistence/broker topology, and ADRs |
| `@mdr-contract` | `.opencode/agents/mdr_contract.md` | Canonical schemas (`contracts/`), Silver transport & Gold wrappers, OCSF mappings, pipeline templates, APIs, DLQs, and test fixtures |
| `@windows-endpoint-agent` | `.opencode/agents/windows_endpoint_agent.md` | Rust Windows endpoint agent: OS telemetry collection, Bronze-to-Silver JSON, local buffering, secure transport, and service lifecycle |
| `@backend-engineer` | `.opencode/agents/backend_engineer.md` | Core MDR backend services, Silver ingestion, Gold OCSF normalization, detection/correlation/scoring engines, DB migrations, and APIs |
| `@frontend-engineer` | `.opencode/agents/frontend_engineer.md` | Analyst console UI, incident timelines, risk/MITRE views, and typed API/WebSocket integration |
| `@rag-architect` | `.opencode/agents/rag_architect.md` | MITRE ATT&CK RAG architecture, ingestion/chunking/embedding/retrieval/reranking design, and citation traceability |
| `@rag-backend-engineer` | `.opencode/agents/rag_backend_engineer.md` | MITRE RAG ingestion, indexing, hybrid retrieval, reranking, and non-blocking evidence-grounded LLM generation |
| `@rag-evaluation-engineer` | `.opencode/agents/rag_evaluation_engineer.md` | RAG evaluation datasets, retrieval/faithfulness metrics, baseline benchmarks, and stage-level failure analysis |
| `@unit-test-engineer` | `.opencode/agents/unit_test_engineer.md` | Isolated, deterministic unit and schema-fixture validation tests |
| `@integration-test-engineer` | `.opencode/agents/integration_test_engineer.md` | Multi-service E2E pipeline, live broker/DB, retry/DLQ, and cross-tenant isolation tests |
| `@cicd-engineer` | `.opencode/agents/cicd_engineer.md` | CI quality gates, non-root containers, MVP packaging, and cloud scale-out deployment |

- **Canonical Contracts:** `contracts/` is the single source of truth;
  never hand-edit generated language models.
- **Use-Case Scenario Catalogs:** MVP detection scenario catalogs
  (`DET-010`, `UC-01`..`UC-06`) live under the lowercase `docs/uc/`
  folder and are the input to Event/Pattern/Correlation contracts.
- **Mandatory Three-Gate Approval Chain (Before `/implement`):**
  1. **Requirement Approval (`/requirement`):** Confirms **what** is
     expected (`docs/requirements/`). Must be approved before `/design`.
  2. **Architecture Approval (`/design` / `/rag-design`):** Confirms
     **how** components interact (`docs/architecture/`, `docs/adr/`).
     Must be approved before `/contract`.
  3. **Contract Approval (`/contract`):** Confirms **what data and
     interfaces** are exchanged (`contracts/`). Must be approved before
     `/implement` or `/rag-implement`.
- **No-Guessing & Escalation Rule:** Implementation agents must stop
  and escalate if any of the three gates is missing or unapproved—never
  invent missing interface details or alter component boundaries.
