# RAG Implementation Approach — MITRE ATT&CK AI Enrichment (Phase 1 MVP)

**Status:** APPROVED - ALL PHASES  
**Owner:** `@rag-backend-engineer` with `@mdr-contract` (contracts) and `@backend-engineer` (pipeline wiring)  
**Related Architecture:** `docs/architecture/MIT_RET_AI_Enrichment_Architecture.md`  
**Related ADRs:** `docs/adr/ADR-0006` (pgvector + PostgreSQL FTS), `docs/adr/ADR-0014` (MITRE RAG design decisions)  
**Related Contracts (authoritative source of truth):** `contracts/pipeline/rag/` (6 schemas; 4 R1-amended at v0.2.0), `contracts/pipeline/detection-finding.schema.json` (v0.2.0), `contracts/pipeline/incident.schema.json` (v0.1.0) — all `APPROVED - PHASE 1 MVP`. Where this plan and a schema disagree, the schema wins; correct this plan, not the schema.  
**Common Project Rules:** `common_project_rules.md` (§2.4 non-blocking, §2.5 deterministic risk scoring, §2.7 tenant isolation)  
**Gate Status:** Gate 1 ✅ | Gate 2 ✅ | Gate 3 ✅ (R1 amendment APPROVED — 2026-11-30) | `/rag-implement` unlocked

---

## A. Prerequisites & Environment

Checklist that must be satisfied before task R1 starts:

- [x] **Gate 1 approved:** MITRE AI Enrichment Requirements (`docs/requirements/components/MIT_AI_Enrichment_Requirements.md`, MIT-001…MIT-007, 2026-11-18)
- [x] **Gate 2 approved:** MITRE RET AI Enrichment Architecture (`MIT_RET_AI_Enrichment_Architecture.md`, 2026-11-26)
- [x] **Gate 3 re-approval complete (R1):** 4 RAG schemas amended to v0.2.0 = `APPROVED - PHASE 1 MVP` (2026-11-30); base approval: `contracts/GATE3_READINESS.md`.
- [ ] **Circuit-breaker + retry/backoff policy** defined via `/rag-design` (pre-flight requirement 3)
- [ ] **Numeric evaluation thresholds + dataset** defined via `/rag-evaluate` (pre-flight requirement 4)
- [x] **Contract drift reconciliation (R1)** completed via `/contract` on 2026-11-30 (classification_reason, os_type filter, tokens_used/token_budget, retrieval→enrichment status mapping)
- [ ] PostgreSQL reachable with `pgvector` extension installed; AOF persistence on
- [ ] Redis reachable with Streams enabled; consumer group `cg.rag`
- [ ] MITRE ATT&CK knowledge base versioned and downloadable offline
- [ ] LLM provider credentials via environment/secret manager; no hardcoded values
- [ ] Observability baseline: structlog JSON logs, OpenTelemetry trace propagation, Prometheus metrics endpoint
- [x] Canonical contracts available under `contracts/`; no schema re-derivation in code

---

## B. Dependency-Ordered Task Breakdown

Tasks are ordered so each consumes only already-built upstream behavior. Each task must pass local lint/type-check/build before handoff.

| ID | Task | Depends on |
| :-- | :--- | :--- |
| R1 | Scoped `/contract` amendment for genuine schema gaps: add `classification_reason` (+ require `classification_category`) to rag-output-envelope; add `os_type` to retrieval-request filters; add `tokens_used`/`token_budget` to model-metadata; define retrieval-status→enrichment-status mapping incl. `degraded`. Plan-vs-schema mismatches are corrected in this document, not in schemas. Align with ADR-0014 Decisions 1–12. | Gate 3 |
| R2 | Consume/validate the already-approved DetectionFinding v0.2.0 enrichment fields (`mitre_mapping_confidence` nullable number, `enrichment_status`, `enrichment_id`, `classification_category`, `classification_reason`, `enrichment` in `pipeline_context`). No contract change. | R1 |
| R3 | Implement knowledge base ingestion: ATT&CK download, section-level chunking (~200-400 tokens), Sentence-Transformers embedding (768-d), pgvector indexing + PostgreSQL FTS (GIN/GiST) | R1 |
| R4 | Implement hybrid retrieval service: BM25 (FTS) + pgvector cosine fusion via RRF, `tenant_id`/`knowledge_visibility`/`os_type` filters applied pre-rerank, top-50 candidates | R3 |
| R5 | Implement reranking service: cross-encoder reranker on top-50 fused → top-10 for generation; fallback to fused candidates on failure | R4 |
| R6 | Implement generation service: LLM provider interface (OpenAI-compatible), 5-second hard timeout, 4,000-token budget, constrained JSON output per MIT-005 | R5 |
| R7 | Implement citation resolver: ATT&CK technique/sub-technique ID resolution (sub-technique encoded in `technique_id`), citation assembly per `attck-knowledge-ref` schema | R6 |
| R8 | Implement output assembler: evidence-category separation (`confirmed_observations` / `evidence_supported_interpretations` / `hypotheses` / `missing_evidence`), `model_metadata`, `classification_category`/`classification_reason` assignment, immutable audit entry | R7 |
| R9 | Wire RAG into pipeline: optional downstream step after Risk Scorer, `try/catch` at pipeline boundary, propagate `enrichment_status` to DetectionFinding | R2, R8 |
| R10 | Wire `enrichment_status` into Incident Builder: include enrichment status in incident output, never re-run RAG or scoring | R9 |
| R11 | Unit tests: risk scoring identity across RAG states, `enrichment_status` fallback, `mitre_mapping_confidence` isolation, cross-tenant isolation | R10 |
| R12 | Integration tests: end-to-end pipeline with RAG unavailable, LLM timeout hard cap 5s, token budget 4K enforcement, enrichment traceable to DetectionFinding via `trace_id`/`event_id` | R10 |
| R13 | Regression: synthetic attack scenarios UC-01 through UC-06 produce verifiable enrichment outputs | R11, R12 |

Critical path once R1–R2 are done: R3 (ingestion) → R4 (retrieval) → R5 (rerank) → R6 (generation) → R7 (citations) → R8 (assembler). R3 can start immediately after R1; R7 may run in parallel with R6 once the generation interface is fixed. R9–R13 are blocked on the upstream detection/risk/incident pipeline, which is not yet implemented (see `docs/implementation-approach/event-detection-implementation-plan.md`).

---

## C. Contract -> Module Map

Every task consumes canonical contracts by repo-relative path. No task may hand-edit or re-derive these schemas.

| Task | Input contract(s) | Output contract(s) |
| :--- | :--- | :--- |
| R1 | `contracts/pipeline/rag/rag-output-envelope.schema.json`, `rag-retrieval-request.schema.json`, `rag-retrieval-response.schema.json`, `model-metadata.schema.json` | Scoped schema amendments: `classification_reason` in envelope, `os_type` in request filters, `tokens_used`/`token_budget` in model-metadata, status mapping incl. `degraded` (no `passages[]`; candidate scores are internal) |
| R2 | `contracts/pipeline/detection-finding.schema.json` (v0.2.0) | Validated DetectionFinding carrying enrichment fields (already approved; no extension) |
| R3 | `contracts/pipeline/rag/knowledge-base-version.schema.json`, ATT&CK knowledge base source | Chunked/embedded knowledge corpus in PostgreSQL (pgvector + FTS) |
| R4 | `contracts/pipeline/rag/rag-retrieval-request.schema.json` | Reranked candidate set (internal); emitted `citations[]` (attck-knowledge-ref) with optional `retrieval_score` |
| R5 | Retrieval request contract + fused candidate set | Reranked top-10 passages |
| R6 | Generation prompt schema + LLM provider interface | Constrained JSON enrichment output |
| R7 | `contracts/pipeline/rag/attck-knowledge-ref.schema.json` | Resolved technique IDs (sub-technique in `technique_id`) emitted as `citations[]` |
| R8 | `contracts/pipeline/rag/rag-output-envelope.schema.json`, `contracts/pipeline/rag/model-metadata.schema.json` | Full enrichment envelope in `pipeline_context.enrichment` |
| R9 | `contracts/pipeline/detection-finding.schema.json` | `enrichment_status` propagated on DetectionFinding |
| R10 | `contracts/pipeline/incident.schema.json` | Incident `findings[]` (`incidentFindingRef`) carry per-finding `enrichment_status` (no top-level field) |
| R11-13 | `contracts/fixtures/rag/golden/**`, `contracts/fixtures/pipeline/**` | Test artifacts |

---

## D. Acceptance Traceability & Definition of Done

Each task's DoD cites at least one requirement ID + acceptance criterion and its contracts. Cross-check against `docs/requirements/MDR_Requirement_Traceability_Matrix.md`.

| Task | Requirement IDs | Acceptance criteria (AC) | Contracts |
| :--- | :--- | :--- | :--- |
| R1 | MIT-001..MIT-007 | Scoped amendments per ADR-0014 Decisions 1–12: `classification_reason` in envelope; `os_type` in retrieval filters; `tokens_used`/`token_budget` in model-metadata; status mapping incl. `degraded` | rag-output-envelope, rag-retrieval-request/response, model-metadata |
| R2 | DET-005, INC-009 | Finding carries `mitre_mapping_confidence`, `enrichment_status`, `classification_category`, `classification_reason` (consume approved v0.2.0 fields) | detection-finding (v0.2.0) |
| R3 | MIT-001, MIT-002 | ATT&CK knowledge base ingested; chunks embedded (768-d); FTS index built; idempotent re-ingestion | knowledge-base-version |
| R4 | MIT-005, common_project_rules §2.7 | Hybrid retrieval with tenant filters pre-rerank; RRF fusion; top-50 candidates | rag-retrieval-request/response |
| R5 | MIT-005 | Cross-encoder reranking top-10 within 5s budget; fallback to fused candidates | rag-retrieval-response |
| R6 | MIT-006 AC-5 | 5-second hard timeout; 4,000-token budget enforced; constrained JSON output | generation service |
| R7 | MIT-005 | ATT&CK technique/sub-technique IDs resolved; citations attached | attck-knowledge-ref |
| R8 | MIT-005, OBS-004 | Evidence-category separation verified; classification assigned; immutable audit entry | rag-output-envelope, model-metadata |
| R9 | MIT-004 | RAG failure/timeout never blocks detection/scoring/incident; `enrichment_status` set | rag-output-envelope |
| R10 | MIT-004, INC-001 | Incident `findings[]` carry per-finding `enrichment_status`; detection never populates risk assessment | incident |
| R11-13 | DET-010, OBS-004, MIT-004 | Golden UC-01..06 pass; cross-tenant isolation; degraded modes verified; risk score identical with/without RAG | fixtures |

**DoD standard for every task:** builds + lint + type-check clean; consumes only the listed contracts; logs structured JSON with `tenant_id`/`trace_id`/`event_id`; does not mutate `ocsf_event`.

---

## E. Test Strategy

### E.1 Golden Fixtures (Silver -> Gold -> DetectionFinding -> Enrichment)

- **Deliverable of R13 (does not exist yet):** create `contracts/fixtures/rag/golden/<uc-id>/` with `silver.json`, `gold.json`, `detection-finding.json`, `rag-enrichment.json`.
- One set per DET-010 scenario: UC-01..UC-06. (Today only generic event goldens exist under `contracts/fixtures/golden/`: 4624, 4688, defender-1116.)
- Include mapped (OCSF) and explicitly identified unmapped examples.
- Validate every fixture against its schema in CI so fixtures cannot drift from contracts.

### E.2 Unit Tests

- Risk score identical when RAG available vs. unavailable (same detection inputs)
- `DetectionFinding.enrichment_status` = `"unavailable"` on LLM timeout (>5s)
- `mitre_mapping_confidence` = 0 when no RAG output; `risk_score` unchanged
- `confirmed_observations` contain only facts from `ocsf_event` / Silver evidence
- Each `evidence_supported_interpretation` cites detection evidence or ATT&CK reference
- `hypotheses` never presented as confirmed observations
- Findings with zero accepted technique matches receive explicit non-MITRE `classification_category` with reason, never null
- ATT&CK coverage metrics exclude non-MITRE classified findings
- Cross-tenant RAG query filtered by `tenant_id` returns no cross-tenant results
- Circuit-breaker opens/stays-open/half-open transitions per failure policy
- Retry/backoff with idempotency (MIT-004 AC-4)

### E.3 Integration Tests

- End-to-end Silver -> Gold -> pattern/correlation -> `DetectionFinding` with enrichment for each UC-01..06
- RAG unavailable/timeout -> incident still produced with `enrichment_status`; no pipeline blocking
- RAG retrieval+reranking+generation ≤ 8 seconds wall-clock at 95th percentile for MVP scale
- LLM timeout hard cap 5 seconds enforced per MIT-006 AC-5
- Token budget 4K enforced per MIT-006 AC-5
- Enrichment output traceable to `DetectionFinding` via `trace_id`/`event_id`
- Classification assignment and any change are immutable-audited and attributable to the finding
- Cross-tenant isolation: no cross-tenant RAG result leakage

### E.4 Failure / DLQ Tests

- Force RAG stage failure -> `enrichment_status` = `unavailable`/`degraded`/`timeout`; incident still produced
- Reranker failure -> skip reranking; use fused candidate set; status = `degraded`
- Embedding/vector DB error -> fallback to lexical-only (BM25); status = `degraded`
- Cross-tenant filter mismatch -> reject at ingress; no RAG attempted; status = `unavailable`; audit log records rejection
- Token budget exceeded -> truncate prompt to 4K; `missing_evidence` notes gaps; status = `completed` (truncated)

---

## F. Risks & Degraded-Mode Behaviors

| Scenario | Required behavior | Task / test |
| :--- | :--- | :--- |
| Content cache/store unavailable | Knowledge base continues using last-known-good version; surface degraded state | R3, R11 |
| RAG unavailable/timeout | Emit finding; `enrichment_status` = `unavailable`/`timeout`; no blocking | R9, E.3 |
| LLM timeout (>5s) | Cancel LLM call; emit enrichment without generation; status = `timeout` | R6, E.3 |
| LLM unavailable/5xx | Skip generation; emit metadata only; status = `unavailable` | R6, E.3 |
| Embedding/vector DB error | Fallback to lexical-only (BM25) retrieval; status = `degraded` | R4, E.4 |
| Reranker failure | Skip reranking; use fused candidate set; status = `degraded` | R5, E.4 |
| Token budget exceeded | Truncate prompt to 4K tokens; surface in `model_metadata`; `missing_evidence` notes gaps | R6, E.4 |
| Knowledge base version mismatch | Return last-successful-version metadata; status = `completed` (stale version) | R3, E.4 |
| Cross-tenant filter mismatch | Reject at ingress; no RAG attempted; status = `unavailable`; audit log records rejection | R4, E.4 |
| Circuit-breaker open | Bypass RAG; status = `unavailable`; pipeline continues | R9, E.2 |
| Config invalid/partial activation | Reject activation; retain prior active version; audit | R1, E.4 |

Key risks: clock drift handling correctness (inherited from event-detection plan), contract drift between RAG output and Incident Builder consumer (R10), tenant-isolation filter bypass (E.3), circuit-breaker flapping under intermittent failures (F, row 9).

---

## G. Deferred (Phase 2+ — do NOT implement in MVP)

- Dedicated vector store replacement for pgvector (FAISS/Chroma/Qdrant/Pinecone)
- Multi-provider LLM routing and failover behind provider interface
- Customer-uploaded detection playbooks and custom knowledge documents
- Advanced rerankers (cross-encoder ensembles, LLM-as-judge)
- Cross-region replication and long retention replay when scale criteria met
- Row-level security (RLS) tenant isolation beyond metadata filters (ADR-0011 future)
- Optional audited re-detection job over retained Gold events
- Kafka/Event Hubs broker migration (ADR-0007 thresholds)

---

## H. Scenario -> Fixture Mapping (to finalize in R13)

| Fixture id | Scenario catalog |
| :--- | :--- |
| uc-01 | `docs/uc/DET-010_UC-01_scenario_catalog.md` |
| uc-02 | `docs/uc/DET-010_UC-02_scenario_catalog.md` |
| uc-03 | `docs/uc/DET-010_UC-03_scenario_catalog.md` |
| uc-04 | `docs/uc/DET-010_UC-04_scenario_catalog.md` |
| uc-05 | `docs/uc/DET-010_UC-05_scenario_catalog.md` |
| uc-06 | `docs/uc/DET-010_UC-06_scenario_catalog.md` |

---

## I. Common Project Rules Compliance

This implementation approach adheres to all relevant invariants in `common_project_rules.md`:

- **§2.1 Bronze/Silver/Gold:** RAG operates on Gold OCSF events only; `ocsf_event` remains strictly immutable; enrichment output isolated in `pipeline_context`
- **§2.2 Time/Identity:** UTC timestamps throughout; `tenant_id`, `agent_id`, `device_id`, `event_id`, `trace_id`, `idempotency_key` propagated across all RAG boundaries
- **§2.3 Five-Stage Separation:** RAG runs downstream of all five detection/correlation stages; does not reimplement any stage
- **§2.4 MITRE RAG Enrichment:** Non-blocking, optional, evidence-grounded; distinguishes confirmed observations from hypotheses; failure never blocks deterministic processing; circuit-breaker + retry/backoff added per pre-flight requirement 3
- **§2.5 Deterministic Risk Scoring:** `detection_confidence`, `mitre_mapping_confidence`, and `risk_score`/`severity` kept distinct; LLM never computes authoritative risk
- **§2.6 Unified Incident Building:** Incident Builder consumes single `DetectionFinding` contract including `enrichment_status`; supports retroactive MITRE tagging via `confirmed_mitre_techniques[]`
- **§2.7 Messaging/Persistence/Security:** Tenant isolation via `tenant_id` metadata filters; untrusted input handling; no hardcoded secrets; observability separate from audit

---

## J. Design Decisions (from ADR-0014)

| # | Decision | Chosen Option | Source |
|---|---|---|---|
| D1 | Vector store | pgvector inside PostgreSQL | ADR-0006 |
| D2 | Retrieval mix | Hybrid BM25 (FTS) + vector cosine fusion via RRF | ADR-0014 Decision 2 |
| D3 | Reranking | Cross-encoder on top-50 fused → top-10 for generation | ADR-0014 Decision 3 |
| D4 | Generation | Constrained JSON output (system inst + few-shot + schema) | ADR-0014 Decision 4 |
| D5 | Tenant isolation | Pre-rerank `tenant_id` metadata filter at retrieval layer | ADR-0014 Decision 5 |
| D6 | Failure mode | Non-blocking; `enrichment_status` propagated; pipeline continues; circuit-breaker + retry/backoff | ADR-0014 Decision 6 + pre-flight |
| D7 | LLM timeout | 5-second hard cap per MIT-006 AC-5 | ADR-0014 Decision 7 |
| D8 | Token budget | 4,000 tokens per enrichment per MIT-006 AC-5 | ADR-0014 Decision 8 |
| D9 | LLM never authoritative | `risk_score`/`severity` deterministic from detection inputs only | ADR-0014 Decision 9 |
| D10 | Lifecycle separation | Offline ingestion/indexing separate from query-time retrieval | ADR-0014 Decision 10 |
| D11 | Output schema | Constrained JSON envelope per MIT-005 | ADR-0014 Decision 11 |
| D12 | Classification | Explicit `mitre_attack` or configured non-MITRE category | ADR-0014 Decision 12 |

---

## K. Key Rules Derived from Decisions

- pgvector + PostgreSQL FTS for MVP vector/lexical retrieval; hybrid fusion via RRF
- Cross-encoder reranker on top-50 candidates, top-10 for generation
- Constrained JSON generation output guaranteeing evidence-category separation
- Pre-rerank `tenant_id` metadata filter; no post-filter-only isolation
- RAG failure never blocks pipeline; `enrichment_status` propagated to DetectionFinding and Incident Builder
- 5-second LLM timeout hard cap; 4,000-token budget per enrichment
- LLM never computes authoritative `risk_score`/`severity`
- Ingestion/indexing separate from query-time retrieval/rerank/generate
- ATT&CK data version associated with each mapping and explanation
- All telemetry and retrieved documents treated as untrusted input
- Circuit-breaker (open/half-open/closed) + retry/backoff policy for retrieval, rerank, LLM calls

---

## L. Canonical Contract Interfaces (authoritative — see `contracts/`)

These schemas are the single source of truth (`APPROVED - PHASE 1 MVP`). The field lists below are copied from the approved schemas; where the earlier draft of this section differed, the schema wins and this section was corrected. Do not re-derive schemas in code.

### L.1 RAG Output Envelope — `contracts/pipeline/rag/rag-output-envelope.schema.json` (v0.1.0)
- Required: `output_version`, `enrichment_id`, `finding_id`, `tenant_id`, `status` (`enrichmentStatus`: `completed|unavailable|degraded|timeout`), `confirmed_observations[]`, `evidence_supported_interpretations[]`, `hypotheses[]`, `missing_evidence[]`, `citations[]` (attck-knowledge-ref), `kb_version` (semver), `generated_at`, `trace_id`.
- Optional: `classification_category` (`mitre_attack|policy_violation|health|operational|anomaly`), `techniques[]`, `model_metadata`, `grounding_policy_version`, `fallback_used`, `latency_ms`.
- `confirmed_observations[]` / `evidence_supported_interpretations[]`: `{ statement, citation_ids[] }`; `hypotheses[]`: `{ statement, rationale, citation_ids[] }`; `missing_evidence[]`: `{ description, suggested_collection? }`.
- **Corrections vs. earlier draft:** field is `status` (not `enrichment_status`), `kb_version` (not `attck_data_version`), `generated_at` (not `generated_at_utc`), `citations` (not `knowledge_refs`); there is currently **no `classification_reason`** and `classification_category` is optional — both addressed by R1 (B2).

### L.2 RAG Retrieval Request — `contracts/pipeline/rag/rag-retrieval-request.schema.json` (v0.1.0)
- Required: `request_id`, `request_version`, `tenant_id`, `finding_id`, `query`, `top_k`, `filters`, `trace_id`, `idempotency_key`, `requested_at`.
- `filters` required: `tenant_id`, `require_tenant_match: true`; optional: `allowed_visibilities[]` (`public|tenant|platform`), `additional_filters{}`.
- Optional: `technique_candidates[]`, `min_score`, `include_hypotheses`, `timeout_ms`.
- **Corrections vs. earlier draft:** `query` (not `query_text`); **no `query_embedding`** (computed server-side); `timeout_ms` (not `timeout_seconds`); **no first-class `os_type`** and no `rerank` flag — `os_type` added by R1 (B3); until then use `additional_filters.os_type`.

### L.3 RAG Retrieval Response — `contracts/pipeline/rag/rag-retrieval-response.schema.json` (v0.1.0)
- Required: `request_id`, `response_version`, `tenant_id`, `status` (`ok|no_results|unavailable|timeout`), `citations[]` (attck-knowledge-ref), `kb_version`, `trace_id`, `generated_at`.
- Optional: `retrieved_count`, `top_k_used`, `latency_ms`.
- **Corrections vs. earlier draft:** the response emits resolved `citations[]` (each may carry `retrieval_score`), **not `passages[]`** with bm25/vector/rrf scores. Candidate fusion and reranking (R4/R5, top-50 → top-10) are **internal**; only final cited chunks are contract-visible. Retrieval `status` has no `degraded`; map rerank/embedding fallback to `degraded` at the enrichment-status layer (R1/B11).

### L.4 DetectionFinding enrichment fields — `contracts/pipeline/detection-finding.schema.json` (v0.2.0)
- In `pipeline_context` (already approved): `mitre_mapping_confidence` (nullable number 0.0–1.0), `enrichment_status` (`enrichmentStatus`), `enrichment_id` (uuid|null), `classification_category`, `classification_reason` (string|null), `enrichment` (object|null; references the RAG output and is never used to compute `risk_score`).
- **Note:** `mitre_mapping_confidence` is numeric (breaking change from string, already applied in v0.2.0). R2 consumes/validates these; no contract change.

### L.5 Model Metadata — `contracts/pipeline/rag/model-metadata.schema.json` (v0.1.0)
- Required: `provider`, `model_id`, `model_version`.
- Optional: `prompt_template_id`, `prompt_template_version`, `temperature`, `max_tokens`, `inference_time_ms`, `generated_at`.
- **Corrections vs. earlier draft:** fields are `model_id`/`model_version` (not `model`/`version`); there is **no `tokens_used`/`token_budget`/`timeout_seconds`** — added by R1 (B5) for MIT-006 AC-5 budget observability.

### L.6 ATT&CK Knowledge Ref — `contracts/pipeline/rag/attck-knowledge-ref.schema.json` (v0.1.0)
- Required: `technique_id` (pattern `^T[0-9]{4}(\.[0-9]{3})?$` — sub-technique encoded here), `document_id`, `chunk_id`, `citation_uri`, `kb_version`.
- Optional: `technique_name`, `tactic_ids[]`, `chunk_version`, `snippet`, `retrieval_score`, `visibility`.
- **Corrections vs. earlier draft:** no separate `sub_technique_id`/`tactic`/`source_citation`; sub-technique is in `technique_id`, tactics in `tactic_ids[]`, source in `citation_uri`.

### L.7 Knowledge Base Version — `contracts/pipeline/rag/knowledge-base-version.schema.json` (v0.1.0)
- Required: `kb_version`, `attck_data_version`, `embedding_model`, `embedding_dimensions`, `index_name`, `built_at`, `status` (`pending|active|deprecated`).
- Optional: `chunker_version`, `document_count`, `chunk_count`, `checksum`.
- **Corrections vs. earlier draft:** no `version_transition_policy`/`ingested_at_utc`; activation governance uses `status` transitions.

---

## M. Failure Modes and Fallback Behavior

| Failure Mode | Behavior | Enrichment Status | Pipeline Impact |
|---|---|---|---|
| LLM timeout (>5s) | Cancel LLM call; emit enrichment without generation | `timeout` | Detection/scoring/incident continue |
| LLM unavailable/5xx | Skip generation; emit metadata only | `unavailable` | Detection/scoring/incident continue |
| Embedding/vector DB error | Fallback to lexical-only (BM25) retrieval | `degraded` | Detection/scoring/incident continue |
| Reranker failure | Skip reranking; use fused candidate set | `degraded` | Detection/scoring/incident continue |
| Token budget exceeded | Truncate prompt to 4K tokens; surface in model_metadata | `completed` (truncated) | Detection/scoring/incident continue; `missing_evidence` notes gaps |
| Knowledge base version mismatch | Return last-successful-version metadata | `completed` (stale version) | Detection/scoring/incident continue; version discrepancy visible |
| Cross-tenant filter mismatch | Reject at ingress; no RAG attempted | `unavailable` | Detection/scoring/incident continue; audit log records rejection |
| Circuit-breaker open | Bypass RAG entirely; emit metadata only | `unavailable` | Detection/scoring/incident continue |
| All failures | `try/catch` at pipeline level; enrichment_status propagated | N/A | Detection/scoring/incident never blocked |

### Non-Blocking Guarantee (MIT-004, common_project_rules §2.4)

> "An enrichment failure, timeout or unavailability shall not block detection, risk scoring or incident creation."
> "AI-generated content shall never be the authoritative source for detection, severity or risk score."

### Fallback Contract

1. RAG Orchestrator wrapped in `try/catch` at pipeline boundary
2. On any failure → `enrichment_status` set accordingly on `DetectionFinding`
3. Incident Builder includes per-finding `enrichment_status` via `incidentFindingRef` in incident output
4. Risk Scorer ignores `mitre_mapping_confidence` when unavailable; `risk_score` remains deterministic from detection inputs only
5. All failures logged with `trace_id`, `event_id`, `tenant_id` for observability

---

## N. Migration Path (Phase 2+)

- Swap pgvector for dedicated vector store (FAISS/Chroma/Qdrant/Pinecone) via retrieval adapter interface without changing pipeline contracts
- Multi-provider LLM routing and failover behind provider interface
- Customer-uploaded detection playbooks and custom knowledge documents; advanced rerankers (cross-encoder ensembles, LLM-as-judge)
- Cross-region replication and long retention replay when scale criteria met
