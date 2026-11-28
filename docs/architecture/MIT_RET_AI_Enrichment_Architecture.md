# MITRE ATT&CK AI Enrichment Architecture

Version: 1.1
Status: APPROVED - ALL PHASES
Gate 2 Approval: 2026-11-26
Scope: Phase 1 Windows MVP, with Phase 2+ multi-OS extensibility seams.
Gate 1 Reference: `docs/requirements/components/MIT_AI_Enrichment_Requirements.md`
approved `APPROVED - ALL PHASES` on 2026-11-18.
Related: `docs/architecture/MDR_End_to_End_Architecture.md` (Section 8),
`docs/architecture/AGT_Windows_Endpoint_Agent_Architecture.md`,
`docs/requirements/components/RSK_Risk_Scoring_Requirements.md`,
`docs/requirements/components/INC_Incident_Requirements.md`.

## 1. Purpose and Audience

This document defines the architecture for the MITRE ATT&CK AI Enrichment
(RAG) component of the MDR platform. It covers component boundaries, data
flows, ingestion vs. query-time lifecycle separation, hybrid retrieval,
reranking, evidence-grounded generation, citation traceability, failure
modes, fallback behavior, and the non-blocking contract with deterministic
detection, correlation, and risk scoring.

Audience: `@rag-architect`, `@rag-backend-engineer`, `@backend-engineer`,
`@mdr-contract`, `@unit-test-engineer`, `@integration-test-engineer`,
`@mdr-architect`.

## 2. Scope and Phased Boundaries

### 2.1 Phase 1 (Windows MVP)

- Windows 10/11 endpoints; target 100 concurrently connected endpoints.
- Non-blocking MITRE ATT&CK RAG runs downstream of detection/correlation
  and risk scoring; enrichment failures never block deterministic processing.
- Hybrid retrieval: PostgreSQL FTS (lexical) + pgvector (semantic) fusion.
- LLM generation behind a provider interface; default 5-second timeout,
  4,000-token budget per enrichment (MIT-006).
- Tenant isolation enforced via `tenant_id` metadata filters on all retrieval
  and generation steps (MIT-006 AC-3, common_project_rules §2.7).
- MVP knowledge source: MITRE ATT&CK knowledge base (structured), with
  document RAG (detection playbooks, investigation guidance) as secondary.
- Findings without an accepted automated ATT&CK technique mapping receive an
  explicit non-MITRE classification (`policy_violation`, `health`,
  `operational`, `anomaly`); ATT&CK coverage metrics exclude non-MITRE activity
  (MIT-007, OBS-004).

### 2.2 Phase 2+ (Future)

- Linux/macOS endpoints and on-prem/cloud servers via existing Silver contract.
- Dedicated vector store replaces pgvector when scale criteria are met.
- Multi-provider LLM support with provider routing and failover.
- Customer-uploaded detection playbooks and custom knowledge documents.
- Advanced rerankers (cross-encoder ensembles, LLM-as-judge).

### 2.3 Seams Preserved

- Ingestion/indexing separate from query-time retrieval/reranking/generation.
- Offline quality evaluation separate from pipeline implementation.
- RAG output flows into `pipeline_context.enrichment`, never mutating
  `ocsf_event` (immutable).
- `tenant_id` isolation across vector, lexical, and LLM metadata filters.
- Provider interface abstracts LLM backend; provider swaps require no code
  changes to detection, correlation, scoring, or incident logic.

## 3. Architectural Principles and Invariants

1. **Non-blocking:** RAG is optional and failure-tolerant; timeouts or
   outages never block detection, correlation, risk scoring, or incident
   creation (MIT-004, common_project_rules §2.4).
2. **Evidence vs. hypothesis separation:** Output strictly separates
   `confirmed_observations`, `evidence_supported_interpretations`,
   `hypotheses`, and `missing_evidence` with traceable citations (MIT-005).
3. **Never authoritative:** RAG output never independently establishes an
   attack; LLMs never compute authoritative `risk_score` or `severity`
   (MIT-004 AC-6, MIT-006 AC-6, common_project_rules §2.5).
4. **Deterministic risk scoring:** `detection_confidence`,
   `mitre_mapping_confidence`, and `risk_score`/`severity` are distinct,
   separately reported metrics (MIT-004, RSK-004).
5. **Tenant isolation:** `tenant_id` enforced at every retrieval and
   generation boundary; cross-tenant RAG access prevented by metadata
   filters prior to reranking (common_project_rules §2.7).
6. **Untrusted input:** All telemetry, command lines, scripts, and retrieved
   documents treated as hostile input; no prompt injection or
   unauthorized action execution permitted (MIT-006 AC-2).
7. **Lifecycle separation:** Document ingestion/indexing separate from
   query-time retrieval/reranking/generation; offline evaluation separate
   from pipeline implementation (common_project_rules §2.4).
8. **Version traceability:** ATT&CK data version associated with each
   mapping and explanation (MIT-003); model/provider/version recorded per
   enrichment output (MIT-006 AC-7).
9. **Explicit classification:** Every finding is classified `mitre_attack` or
   an explicit non-MITRE category; it is never left unclassified, and the
   classification assignment is immutable-audited (MIT-007, RSK-006, INC-009).

## 4. Component Architecture

### 4.1 Component Boundaries

| Component | Owns | Must not own |
|---|---|---|
| RAG Orchestrator | Coordinates retrieval → rerank → generate → output assembly | Detection logic, scoring authority, incident content |
| Knowledge Base Service | MITRE ATT&CK document ingestion, chunking, embedding, indexing | OCSF event normalization, detection rules |
| Retrieval Service | Hybrid BM25 + vector fusion with tenant metadata filters | Reranking, generation |
| Reranking Service | Cross-encoder reranking of fused candidates | Initial retrieval, generation |
| Generation Service | LLM-backed evidence-grounded generation with citations | Risk scoring, incident building |
| Citation Resolver | Resolves ATT&CK technique/sub-technique IDs, source citations | Knowledge ingestion |
| Output Assembler | Builds `confirmed_observations` / `evidence_supported_interpretations` / `hypotheses` / `missing_evidence` / `knowledge_refs` / `model_metadata` | Validation of detection correctness |

### 4.2 Component Catalog

| Component | Phase 1 MVP | Phase 2+ target |
|---|---|---|
| RAG Orchestrator | Python 3.12 async, provider-agnostic interface | Horizontal scaled workers |
| Knowledge Base Service | Python, offline ATT&CK ingestion, pgvector + PostgreSQL FTS | Dedicated vector store, document RAG |
| Retrieval Service | PostgreSQL FTS + pgvector cosine fusion | Dedicated vector DB, hybrid cloud search |
| Reranking Service | Cross-encoder reranker (top-50) | Cross-encoder ensemble, LLM-as-judge |
| Generation Service | LLM behind provider interface (OpenAI-compatible), 5s timeout, 4K-token budget | Multi-provider routing, failover |
| Citation Resolver | ATT&CK technique/sub-technique ID resolver | Extended MITRE frameworks |
| Output Assembler | Evidence-category separation, citation assembly | Extended citation formats |

### 4.3 Relationship to Other Components

```
Detection Finding (Gold OCSF event + pipeline_context)
    │
    ▼
Risk Scorer → deterministic risk_score/severity → DetectionFinding
    │
    ▼ (optional, non-blocking downstream step)
RAG Orchestrator
    ├── Retrieval Service (BM25 + pgvector, tenant_id filter)
    ├── Reranking Service (cross-encoder)
    └── Generation Service (LLM, citations)
    │
    ▼
Enrichment Output → pipeline_context.enrichment
    ├── classification_category (mitre_attack | non-MITRE category)
    ├── classification_reason
    ├── confirmed_observations
    ├── evidence_supported_interpretations
    ├── hypotheses
    ├── missing_evidence
    ├── knowledge_refs (ATT&CK IDs, citations)
    └── model_metadata (provider, model, version)
    │
    ▼
Incident Builder → Gold incident (includes enrichment_status)
```

## 5. End-to-End Data Flow

### 5.1 Query-Time Flow (per DetectionFinding)

```
1. DetectionFinding emitted (Pattern Template or Correlation Template)
2. Risk Scorer computes deterministic risk_score/severity (no RAG dependency)
3. RAG Orchestrator invoked as optional downstream step:
   a. Extract query features from DetectionFinding:
      - event_type, class_uid, technique hints, detection content version
      - tenant_id, device_id, agent_id, trace_id, idempotency_key
   b. Retrieval Service:
      - Lexical: PostgreSQL FTS on MITRE ATT&CK knowledge corpus
      - Vector: pgvector cosine similarity on embedded query
      - Filters: tenant_id, knowledge_visibility, os_type
      - Fusion: RRF (Reciprocal Rank Fusion) of BM25 + vector results
   c. Reranking Service:
      - Cross-encoder reranks top-50 fused candidates
      - Output: top-10 ranked passages
   d. Generation Service:
      - Assemble context from top passages + DetectionFinding evidence
      - Prompt: system instruction + few-shot + constrained JSON schema
      - LLM call (5s timeout, 4K-token budget)
      - Output separates confirmed_observations / evidence_supported_interpretations /
        hypotheses / missing_evidence
   e. Citation Resolver:
      - Map ATT&CK technique/sub-technique IDs to canonical references
      - Attach citation metadata to each interpretation/hypothesis
   f. Output Assembler:
      - Build enrichment output envelope
      - Record model_metadata (provider, model, version, timestamp, token usage)
   g. Classification:
      - Assign `classification_category = mitre_attack` when an automated
        technique mapping is accepted
      - Otherwise assign a configured non-MITRE category
        (`policy_violation`/`health`/`operational`/`anomaly`)
      - Record `classification_reason`, classification source and an immutable
        audit entry; a zero-technique match is a completed enrichment, not a
        failure
4. Enrichment status attached to DetectionFinding:
   - "completed" | "unavailable" | "degraded" | "timeout"
5. Incident Builder consumes DetectionFinding → Gold incident
   - Includes enrichment_status in incident output
   - Never re-runs RAG or scoring
```

### 5.2 Ingestion/Indexing Flow (offline, separate from query-time)

```
1. MITRE ATT&CK knowledge base downloaded (versioned, offline)
2. Document Processing:
   a. Chunking: section-level chunks per ATT&CK technique/sub-technique
   b. Metadata extraction: technique ID, tactic, platform, data sources
3. Embedding Generation:
   - Sentence-Transformers embedding model per chunk
   - Store vector in pgvector index
4. Lexical Indexing:
   - PostgreSQL FTS index on chunk text + metadata
5. Idempotency:
   - Re-ingestion of same version is idempotent (delete + re-insert)
   - Version transitions preserve previous version's data for traceability
```

## 6. Key Design Decisions and Alternatives

| Decision | Chosen | Alternative Considered | Trade-off |
|---|---|---|---|
| Vector store | pgvector inside PostgreSQL | Dedicated vector DB (FAISS, Chroma, Qdrant) | pgvector sufficient for MVP scale (100 endpoints); dedicated store adds infra complexity but scales better in Phase 2+ |
| Retrieval mix | Hybrid: BM25 (FTS) + vector cosine fusion | Vector-only or keyword-only | Hybrid improves recall for security telemetry (event IDs, paths) while vector catches semantic similarity; adds fusion complexity |
| Reranking | Cross-encoder reranker on top-50 | No reranking; larger candidate set | Precision boost without excessive cost; adds latency (~500ms) within 5s budget |
| Generation | LLM behind provider interface, constrained JSON output | Open-ended generation | Constrained output guarantees evidence-category separation; reduces LLM flexibility but satisfies MIT-005 |
| Tenant isolation | `tenant_id` metadata filter pre-rerank | No isolation; post-filter results | Metadata filtering prevents cross-tenant leakage at retrieval; post-filtering risks exposing results before filtering |
| Failure mode | Enrichment status = "unavailable"; pipeline continues | Retry indefinitely; block pipeline | Non-blocking per MIT-004; "unavailable" status surfaces to operators via incident |
| LLM timeout | 5 seconds (MIT-006 AC-5) | Longer/no timeout | 5s ensures pipeline SLA; may truncate complex queries; truncated context noted in `missing_evidence` |
| Token budget | 4,000 tokens per enrichment (MIT-006 AC-5) | Unlimited/no budget | Cost control and latency bound; may omit some context; `missing_evidence` surfaces gaps |
| Zero-technique match | Explicit non-MITRE `classification_category` with reason | Leave unclassified; consumers infer absence | Avoids ambiguous findings and keeps ATT&CK coverage metrics clean; requires configured defaults and detection-content hints (MIT-007) |

## 7. Chunking, Embedding, Retrieval and Reranking Choices

### 7.1 Chunking

- **Strategy:** Section-level chunks per ATT&CK technique/sub-technique (e.g., "T1543.003: Create or Modify System Process: Windows Service").
- **Chunk size:** ~200-400 tokens per chunk; preserves technique context without diluting specificity.
- **Metadata per chunk:** technique ID, sub-technique ID, tactic, platforms, data sources, ATT&CK data version, source URL.
- **Idempotent:** Re-ingestion of same ATT&CK version replaces chunk set atomically.

### 7.2 Embedding

- **Model:** Sentence-Transformers `all-MPNet-base-v2` (or equivalent open-source model).
- **Dimension:** 768-dimensional vectors stored in pgvector.
- **Provider-agnostic:** Embedding model swappable behind interface (MIT-006 AC-1).
- **Version:** Embedding model version recorded for reproducibility.

### 7.3 Retrieval

- **Lexical:** PostgreSQL Full-Text Search (FTS) on chunk text + technique metadata.
- **Vector:** pgvector cosine similarity on embedded query vs. indexed chunk vectors.
- **Fusion:** Reciprocal Rank Fusion (RRF) combining BM25 ranks + vector ranks.
- **Filters:** `tenant_id`, `knowledge_visibility`, `os_type` applied at retrieval layer before reranking.
- **Candidate set:** Top-50 fused results passed to reranker.

### 7.4 Reranking

- **Model:** Cross-encoder reranker on query + candidate passage pairs.
- **Input:** Top-50 fused candidates.
- **Output:** Top-10 reranked passages for generation context.
- **Fallback:** Skip reranking on failure; use fused candidates as-is.

## 8. Generation, Grounding and Citation Approach

### 8.1 Output Schema (per MIT-005 and mdr-event-processing-pipeline §3)

```json
{
  "enrichment_id": "uuid",
  "trace_id": "uuid",
  "event_id": "uuid",
  "tenant_id": "uuid",
  "enrichment_status": "completed|unavailable|degraded|timeout",
  "classification_category": "mitre_attack|policy_violation|health|operational|anomaly",
  "classification_reason": "...",
  "confirmed_observations": [
    {"text": "...", "evidence_ref": "DET-008:AGT-004", "source": "ocsf_event"}
  ],
  "evidence_supported_interpretations": [
    {"text": "...", "supporting_evidence": ["DET-008:AGT-004"], "attck_ref": "T1543.003", "confidence": "high"}
  ],
  "hypotheses": [
    {"text": "...", "confidence": "low", "missing_evidence": ["user_account", "network_details"]}
  ],
  "missing_evidence": ["user_account", "network_connection_details"],
  "knowledge_refs": [
    {"technique_id": "T1543.003", "sub_technique_id": null, "tactic": "Persistence", "source_citation": "MITRE ATT&CK v14.1"}
  ],
  "model_metadata": {
    "provider": "openai",
    "model": "gpt-4o-mini",
    "version": "2024-05-13",
    "temperature": 0.0,
    "timeout_seconds": 5,
    "token_budget": 4000,
    "tokens_used": 2100,
    "timestamp_utc": "2026-11-18T..."
  },
  "attck_data_version": "14.1",
  "generated_at_utc": "2026-11-18T..."
}
```

### 8.2 Grounding Rules

- `confirmed_observations`: Direct facts present in `ocsf_event` / Silver evidence. No LLM inference required.
- `evidence_supported_interpretations`: Inferences backed by retrieved ATT&CK knowledge. Each must cite detection evidence and/or ATT&CK reference.
- `hypotheses`: Unconfirmed analytical possibilities. Must be labeled as hypotheses, never presented as confirmed observations.
- `missing_evidence`: Telemetry/artifacts needed to confirm or rule out hypotheses. Explicitly listed.
- `knowledge_refs`: Traceable citations — ATT&CK technique/sub-technique IDs, source corpus, data version.
- `model_metadata`: Provider, model, version, temperature, token budget, timestamp recorded per enrichment output.
- `classification_category`: `mitre_attack` when an automated technique mapping is accepted; otherwise an explicit non-MITRE category (`policy_violation`, `health`, `operational`, `anomaly`). Never null or absent.
- `classification_reason`: Deterministic reason (configured default or detection-content hint) for the assigned category; retained with the finding and audit record.

### 8.3 Citation Traceability

- Each `evidence_supported_interpretation` references `supporting_evidence` (DetectionFinding IDs) and `attck_ref` (ATT&CK technique ID).
- Each `knowledge_ref` maps to canonical ATT&CK technique/sub-technique ID with source citation and ATT&CK data version.
- Enrichment output traceable to the `DetectionFinding` and incident it explains via `trace_id` and `event_id`.

## 9. Failure Modes, Timeout and Fallback Behavior

| Failure Mode | Behavior | Enrichment Status | Pipeline Impact |
|---|---|---|---|
| LLM timeout (>5s) | Cancel LLM call; emit enrichment without generation | `timeout` | Detection/scoring/incident continue |
| LLM unavailable/5xx | Skip generation; emit metadata only | `unavailable` | Detection/scoring/incident continue |
| Embedding/vector DB error | Fallback to lexical-only (BM25) retrieval | `degraded` | Detection/scoring/incident continue |
| Reranker failure | Skip reranking; use fused candidate set | `degraded` | Detection/scoring/incident continue |
| Token budget exceeded | Truncate prompt to 4K tokens; surface in model_metadata | `completed` (truncated) | Detection/scoring/incident continue; `missing_evidence` notes gaps |
| Knowledge base version mismatch | Return last-successful-version metadata | `completed` (stale version) | Detection/scoring/incident continue; version discrepancy visible |
| Cross-tenant filter mismatch | Reject at ingress; no RAG attempted | `unavailable` | Detection/scoring/incident continue; audit log records rejection |
| All failures | `try/catch` at pipeline level; enrichment_status propagated | N/A | Detection/scoring/incident never blocked |

### 9.1 Fallback Contract

1. RAG Orchestrator wrapped in `try/catch` at pipeline boundary.
2. On any failure → `enrichment_status` set accordingly on `DetectionFinding`.
3. Incident Builder includes `enrichment_status` in incident output.
4. Risk Scorer ignores `mitre_mapping_confidence` when unavailable; `risk_score` remains deterministic from detection inputs only.
5. All failures logged with `trace_id`, `event_id`, `tenant_id` for observability.

### 9.2 Non-Blocking Guarantee

Per MIT-004 and common_project_rules §2.4:
- "An enrichment failure, timeout or unavailability shall not block detection, risk scoring or incident creation."
- "AI-generated content shall never be the authoritative source for detection, severity or risk score."

## 10. Technical Stack Matrix

| Layer | Phase 1 MVP | Phase 2+ target |
|---|---|---|
| Language/runtime | Python 3.12, asyncio | Same |
| RAG orchestration | Python async, FastAPI/asyncio | Horizontal scaled workers |
| Vector store | pgvector (PostgreSQL extension) | Dedicated vector DB (FAISS/Chroma/Qdrant/Pinecone) |
| Lexical search | PostgreSQL FTS (GIN/GiST indexes) | Elasticsearch/OpenSearch |
| Embedding model | Sentence-Transformers `all-MPNet-base-v2` | Pluggable model registry |
| Reranker | Cross-encoder reranker | Cross-encoder ensemble, LLM-as-judge |
| LLM provider | OpenAI-compatible interface | Multi-provider routing, failover |
| Knowledge base | MITRE ATT&CK (offline, versioned) | MITRE + customer playbooks + document RAG |
| Tenant isolation | `tenant_id` metadata filter (vector + FTS) | Same + vector/lexical RAG metadata filters |
| Observability | structlog JSON, OpenTelemetry, Prometheus | Same, centralized |
| Audit | Immutable enrichment logs with trace_id/event_id | Same |

## 11. Security Architecture

- Strict `tenant_id` isolation across vector store, FTS index, LLM prompts, and
  retrieval results; derive `tenant_id` from verified JWT claims and reject
  mismatches.
- Treat all telemetry (`cmd_line`, paths, registry values, scripts) and
  retrieved documents as untrusted input — parameterized queries, no raw SQL,
  no prompt injection vectors.
- Sensitive data and secrets minimized or excluded from prompts (MIT-006 AC-4).
- Retrieval and generation restricted to requesting tenant's data
  (MIT-006 AC-3).
- Secrets via environment/secret manager; never hardcoded.
- Enrichment output audit logged with `trace_id`, `event_id`, `tenant_id`.
- XSS escaping on frontend rendering of enrichment content.

## 12. Observability and Audit

- Structured single-line JSON logs with `timestamp`, `level`, `service`,
  `env`, `tenant_id`, `trace_id`, `event_id`; redact secrets.
- W3C `traceparent`/`trace_id` propagated from DetectionFinding through RAG
  to Incident Builder.
- Metrics: RAG retrieval latency, rerank latency, generation latency, timeout
  rate, DLQ rate for failed enrichment, tenant isolation violations.
- Operational telemetry kept separate from durable security/audit records.
- Enrichment output recorded as audit-relevant artifact (before/after hashes
  for immutability).
- Classification assignment and any subsequent change recorded in the immutable
  audit trail with `trace_id`, `event_id`, `tenant_id`, category and reason
  (MIT-007 AC-8).

## 13. Contract Interfaces for @mdr-contract (Gate 3)

The following schemas must be defined before implementation:

1. **RAG output envelope** — `classification_category`, `classification_reason`, `confirmed_observations`, `evidence_supported_interpretations`, `hypotheses`, `missing_evidence`, `knowledge_refs`, `model_metadata`, `enrichment_status`, `trace_id`, `event_id`, `tenant_id`, `attck_data_version`, `generated_at_utc`.
2. **RAG retrieval request** — `query_text`, `query_embedding`, `filters: {tenant_id, knowledge_visibility, os_type}`, `top_k, rerank, timeout_seconds`.
3. **RAG retrieval response** — ranked passages with metadata (technique ID, tactic, source, score, citation).
4. **DetectionFinding extension** — `mitre_mapping_confidence`, `enrichment_status`, `enrichment_id`, `classification_category`, `classification_reason`.
5. **Risk assessment schema** — `detection_confidence`, `mitre_mapping_confidence`, `risk_score`, `severity`, `factors[{name, weight, value, reason}]`.
6. **Model metadata schema** — provider, model, version, temperature, token_budget, tokens_used, timestamp_utc.
7. **ATT&CK knowledge ref schema** — technique_id, sub_technique_id, tactic, source_citation, attck_data_version.
8. **Knowledge base version contract** — ATT&CK data version identifier, version transition policy.

## 14. Implementation Tasks

| Task | Owner | Description |
|---|---|---|
| Define RAG output schema | `@mdr-contract` | JSON schema for enrichment output envelope |
| Define retrieval request/response | `@mdr-contract` | Hybrid retrieval contract with tenant filters |
| Extend DetectionFinding | `@mdr-contract` | Add `mitre_mapping_confidence`, `enrichment_status` |
| Implement knowledge base ingestion | `@rag-backend-engineer` | ATT&CK download, chunking, embedding, pgvector indexing |
| Implement hybrid retrieval | `@rag-backend-engineer` | BM25 + pgvector fusion with tenant metadata filters |
| Implement reranking | `@rag-backend-engineer` | Cross-encoder reranker on fused candidates |
| Implement generation | `@rag-backend-engineer` | LLM provider interface, 5s timeout, 4K-token budget, constrained JSON |
| Implement citation resolver | `@rag-backend-engineer` | ATT&CK technique ID resolver, citation assembly |
| Implement output assembler | `@rag-backend-engineer` | Evidence-category separation, `knowledge_refs`, `model_metadata`, `classification_category`, `classification_reason` |
| Implement classification assignment | `@rag-backend-engineer` | Assign `mitre_attack` or configured non-MITRE category; record reason and immutable audit entry |
| Wire RAG into pipeline | `@backend-engineer` | Optional downstream step after Risk Scorer; `try/catch` fallback |
| Wire enrichment_status into Incident Builder | `@backend-engineer` | Include enrichment status in incident output |
| Unit tests: risk scoring with/without RAG | `@unit-test-engineer` | Deterministic risk score identical across RAG states |
| Unit tests: enrichment_status fallback | `@unit-test-engineer` | `unavailable` set on timeout/failure |
| Integration test: RAG unavailable pipeline | `@integration-test-engineer` | Incidents generated without MITRE context; no blocking |
| Integration test: cross-tenant isolation | `@integration-test-engineer` | `tenant_id` filter prevents cross-tenant RAG results |
| Regression: synthetic attack scenarios | `@unit-test-engineer` | UC-01 through UC-06 produce verifiable enrichment outputs |

## 15. Test and Evaluation Acceptance Criteria

### Unit Tests
- Risk score identical when RAG available vs. unavailable (same detection inputs).
- `DetectionFinding.enrichment_status` = `"unavailable"` on LLM timeout (>5s).
- `mitre_mapping_confidence` = 0 when no RAG output; `risk_score` unchanged.
- `confirmed_observations` contain only facts from `ocsf_event` / Silver evidence.
- Each `evidence_supported_interpretation` cites detection evidence or ATT&CK reference.
- `hypotheses` never presented as confirmed observations.
- Findings with zero accepted technique matches receive an explicit non-MITRE `classification_category` with a reason, never null.
- ATT&CK coverage metrics exclude non-MITRE classified findings.
- Cross-tenant RAG query filtered by `tenant_id` returns no cross-tenant results.

### Integration Tests
- End-to-end pipeline with RAG unavailable → incidents generated without MITRE context; no pipeline blocking.
- RAG retrieval+reranking+generation ≤ 8 seconds wall-clock at 95th percentile for MVP scale.
- LLM timeout hard cap 5 seconds enforced per MIT-006 AC-5.
- Token budget 4K enforced per MIT-006 AC-5.
- Enrichment output traceable to `DetectionFinding` via `trace_id`/`event_id`.
- Classification assignment and any change are immutable-audited and attributable to the finding.

### Evaluation (Offline, per `@rag-evaluation-engineer`)
- Retrieval recall@k on synthetic MITRE ATT&CK scenarios (UC-01 through UC-06).
- Citation correctness: every `attck_ref` maps to valid ATT&CK technique ID.
- Evidence-category separation verified: no `hypotheses` text appears in `confirmed_observations`.
- Tenant isolation verified across 3 synthetic tenants with overlapping ATT&CK queries.

## 16. Gate 2 Status

This architecture is `APPROVED - ALL PHASES` with Gate 2 Approval recorded on
2026-11-26. Gate 2 is locked; `@mdr-contract` schema authoring under `/contract`
(Gate 3) is now unlocked.
