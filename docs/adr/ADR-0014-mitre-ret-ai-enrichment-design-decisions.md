# ADR-0014: MITRE ATT&CK AI Enrichment Design Decisions

Status: APPROVED - ALL PHASES
Date: 2026-11-19
Gate 2 Approval: 2026-11-26
Related Requirements: MIT-001, MIT-002, MIT-003, MIT-004, MIT-005, MIT-006,
  MIT-007, OBS-004
Related Architecture: `docs/architecture/MIT_RET_AI_Enrichment_Architecture.md`,
`docs/architecture/MDR_End_to_End_Architecture.md`,
`docs/adr/ADR-0006`

## Context

The MITRE ATT&CK AI Enrichment (RAG) component must provide security context
for detected activities while remaining non-blocking, evidence-grounded, and
tenant-isolated. Multiple architectural choices are needed for vector store,
retrieval mix, reranking, generation approach, tenant isolation, failure mode,
LLM timeout, and token budget.

## Options Considered

### Decision 1: Vector store

1. **Dedicated vector database** (FAISS, Chroma, Qdrant, Pinecone). Strong
   vector performance but adds a new stateful component to operate, back up and
   secure in the single-host MVP.
2. **pgvector inside PostgreSQL** plus PostgreSQL full-text search. Reuses the
   existing system of record, keeps one backup/security model, and supports
   metadata filters in SQL.

**Decision:** Option 2 — pgvector + PostgreSQL FTS for the MVP. (ADR-0006)

### Decision 2: Retrieval mix

1. **Hybrid BM25 (FTS) + vector cosine fusion.** Combines lexical matching
   (technique IDs, paths, event IDs) with semantic similarity; uses Reciprocal
   Rank Fusion (RRF).
2. **Vector-only.** Catches semantic similarity but loses exact keyword
   matching quality for security telemetry.
3. **Keyword-only.** Precise for technique IDs/paths but misses semantic
   relationships between techniques and tactics.

**Decision:** Option 2 — Hybrid BM25 + vector cosine fusion. Hybrid improves
recall for security telemetry while vector catches semantic similarity; adds
fusion complexity but is justified for MVP recall needs.

### Decision 3: Reranking

1. **Cross-encoder reranker on top-50 fused candidates.** Precision boost
   without excessive cost; adds ~500ms latency within the 5s budget.
2. **No reranking; larger candidate set.** Simpler but lower precision;
   requires more candidates passed to generation, increasing token cost.

**Decision:** Option 2 — Cross-encoder reranker on top-50 fused candidates,
outputting top-10 for generation. Fallback: skip reranking on failure; use
fused candidates as-is.

### Decision 4: Generation approach

1. **Open-ended generation.** Maximum LLM flexibility but cannot guarantee
   evidence-category separation required by MIT-005.
2. **Constrained JSON output** (system instruction + few-shot + constrained
   JSON schema). Guarantees `confirmed_observations` /
   `evidence_supported_interpretations` / `hypotheses` / `missing_evidence`
   separation; reduces LLM flexibility but satisfies MIT-005.

**Decision:** Option 2 — Constrained JSON output. MIT-005 requires strict
evidence-category separation; constrained output is the reliable mechanism.

### Decision 5: Tenant isolation

1. **Pre-rerank `tenant_id` metadata filter.** Prevents cross-tenant leakage at
   retrieval; results never exposed to generation before filtering.
2. **Post-filtering results.** Simpler but risks exposing cross-tenant results
   before filtering; less secure.

**Decision:** Option 1 — Pre-rerank `tenant_id` metadata filter applied at
retrieval layer before reranking and generation. (MIT-006 AC-3,
common_project_rules §2.7)

### Decision 6: Failure mode

1. **Block pipeline on RAG failure.** Stronger consistency but violates
   non-blocking requirement; detection/scoring/incident creation blocked.
2. **Enrichment status = "unavailable"/"degraded"/"timeout"; pipeline
   continues.** Non-blocking per MIT-004; status surfaces to operators via
   incident output.

**Decision:** Option 2 — Non-blocking failure mode. RAG Orchestrator wrapped in
try/catch at pipeline boundary; enrichment_status propagated to DetectionFinding
and Incident Builder. Detection/scoring/incident never blocked.

### Decision 7: LLM timeout

1. **Longer/no timeout.** More time for complex queries but risks pipeline SLA
   violations and unbounded latency.
2. **5-second hard cap.** Ensures pipeline SLA; may truncate complex queries;
   truncated context noted in `missing_evidence`.

**Decision:** Option 2 — 5-second hard timeout per MIT-006 AC-5. Timeout
cancels LLM call; enrichment emitted without generation; status = "timeout".

### Decision 8: Token budget

1. **Unlimited/no budget.** No cost bound; risk of long-running generation and
   high token costs per enrichment.
2. **4,000-token budget per enrichment.** Cost control and latency bound;
   may omit some context; `missing_evidence` surfaces gaps.

**Decision:** Option 2 — 4,000-token budget per MIT-006 AC-5. Prompt truncated
to 4K tokens; truncation surfaced in `model_metadata`; missing_evidence notes
gaps.

### Decision 9: Generation never authoritative

1. **LLM output can influence risk_score/severity.** Simpler integration but
   allows unsupported hypotheses to inflate risk; violates deterministic
   scoring principle.
2. **LLM output never computes authoritative risk_score/severity.** Risk
   scoring remains deterministic from detection inputs only; MITRE mapping
   confidence kept distinct from detection confidence and risk score.

**Decision:** Option 2 — LLM never computes authoritative risk_score or
severity. `detection_confidence`, `mitre_mapping_confidence`, and
`risk_score`/`severity` are distinct, separately reported metrics.
(MIT-004 AC-6, MIT-006 AC-6, common_project_rules §2.5)

### Decision 10: Ingestion/query-time lifecycle separation

1. **Mixed ingestion/query-time pipeline.** Simpler code but couples offline
   document processing with real-time enrichment; harder to test and scale.
2. **Separate ingestion/indexing pipeline from query-time retrieval.**
   Offline ATT&CK download, chunking, embedding, FTS indexing separate from
   per-DetectionFinding query-time retrieval/rerank/generate; offline
   evaluation separate from pipeline implementation.

**Decision:** Option 2 — Lifecycle separation maintained. Ingestion is offline
and versioned; query-time is per-DetectionFinding; offline quality evaluation
is separate from pipeline implementation.

### Decision 11: Output schema

1. **Ad-hoc LLM output without schema.** Simpler prompt but cannot guarantee
   evidence-category separation or citation traceability.
2. **Constrained JSON envelope** with `enrichment_id`, `trace_id`, `event_id`,
   `tenant_id`, `enrichment_status`, `confirmed_observations`,
   `evidence_supported_interpretations`, `hypotheses`, `missing_evidence`,
   `knowledge_refs`, `model_metadata`, `attck_data_version`, `generated_at_utc`.
   Grounding rules define each category precisely.

**Decision:** Option 2 — Constrained JSON output schema per MIT-005 and
mdr-event-processing-pipeline §3. Output traceable to DetectionFinding via
trace_id/event_id; model_metadata records provider/model/version/timeout/tokens.

### Decision 12: Zero-technique match and classification category

1. **Leave findings unclassified when no technique matches; consumers infer
   absence.** Ambiguous for analysts and pollutes ATT&CK coverage metrics with
   operational noise.
2. **Require an explicit classification at the enrichment boundary.** A finding
   is classified `mitre_attack` when an automated technique mapping is accepted;
   otherwise it receives an explicit non-MITRE category
   (`policy_violation`/`health`/`operational`/`anomaly`) from configured
   defaults and detection-content hints. A zero-technique match is a valid
   completed enrichment with empty suggested techniques; coverage dashboards
   exclude non-MITRE categories.

**Decision:** Option 2 — Explicit `classification_category` assigned at the
enrichment boundary. Automated matches classify as `mitre_attack`; unmatched
findings receive a configured non-MITRE category; ATT&CK coverage metrics
exclude non-MITRE activity. Each classification assignment and subsequent
change is recorded in the immutable audit trail. (MIT-007, OBS-004)

## Decision

Adopt all twelve decisions above as the MITRE ATT&CK AI Enrichment
architecture.

Key rules:
- pgvector + PostgreSQL FTS for MVP vector/lexical retrieval; hybrid fusion
  via RRF.
- Cross-encoder reranker on top-50 candidates, top-10 for generation.
- Constrained JSON generation output guaranteeing evidence-category separation.
- Pre-rerank `tenant_id` metadata filter; no post-filter-only isolation.
- RAG failure never blocks pipeline; enrichment_status propagated.
- 5-second LLM timeout hard cap; 4,000-token budget per enrichment.
- LLM never computes authoritative risk_score/severity.
- Ingestion/indexing separate from query-time retrieval/rerank/generate.
- ATT&CK data version associated with each mapping and explanation.
- All telemetry and retrieved documents treated as untrusted input.

## Trade-offs

- pgvector performance below dedicated vector DBs at very large scale;
  acceptable for ATT&CK corpus and MVP load; migration path to dedicated store
  via adapter interface.
- Hybrid fusion adds ranking logic and tuning effort but improves recall for
  security telemetry.
- Cross-encoder adds ~500ms latency within the 5s budget; fallback to fused
  candidates on failure.
- Constrained JSON reduces LLM flexibility but guarantees MIT-005
  evidence-category separation.
- Pre-rerank tenant filtering prevents leakage but requires tenant-aware
  retrieval queries.
- Non-blocking failure mode means some incidents lack MITRE context; status
  surfaces to analysts.
- 5s timeout and 4K-token budget may truncate complex queries; gaps noted in
  missing_evidence.
- Deterministic risk scoring means MITRE context informs but never overrides
  severity.

## Security and Failure Impact

- Cross-tenant RAG access prevented by `tenant_id` metadata filter before
  reranking; cross-tenant filter mismatch rejects at ingress.
- All telemetry (`cmd_line`, paths, registry values, scripts) and retrieved
  documents treated as hostile input; parameterized queries, no prompt
  injection vectors.
- Sensitive data and secrets minimized or excluded from prompts (MIT-006 AC-4).
- Enrichment output and classification assignments audit logged with
  `trace_id`, `event_id`, `tenant_id`; before/after hashes for immutability.
- RAG failure degrades enrichment only; detection/scoring/incident continue
  (non-blocking guarantee per MIT-004).

## Migration Path

- Phase 2+: Swap pgvector for dedicated vector store (FAISS/Chroma/Qdrant/
  Pinecone) via retrieval adapter interface without changing pipeline
  contracts.
- Phase 2+: Multi-provider LLM routing and failover behind provider interface.
- Phase 2+: Customer-uploaded detection playbooks and custom knowledge
  documents; advanced rerankers (cross-encoder ensembles, LLM-as-judge).
- Phase 2+: Cross-region replication and long retention replay when scale
  criteria met.
