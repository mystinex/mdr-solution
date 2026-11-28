---
name: rag-architecture
description: Designing RAG systems: component boundaries, data flow, design decisions and trade-offs.
---

# RAG Architecture

Use when designing a RAG system or major capability, changing component boundaries, or reviewing architectural trade-offs.

## Workflow
1. Understand use case, users, data sources, expected answers, and non-functional needs (latency, scale, reliability, privacy, cost).
2. Inspect the repository and reuse existing components and conventions.
3. Map the flow: ingest, extract, chunk, embed, index, retrieve, rerank, assemble context, generate, return.
4. Define each component's responsibility, interface, data ownership and lifecycle.
5. Plan failure handling, observability and evaluation.
6. Compare options and record the choice.

## Design rules
- Choose the simplest design that meets the requirements.
- Keep ingestion/indexing separate from query-time retrieval and generation.
- Put providers behind interfaces only when replacement is a realistic need.
- Keep IDs, source references and metadata through the whole pipeline.
- Keep configuration explicit, not scattered.
- Make ingestion and indexing idempotent; plan updates, deletion and re-indexing.
- Design citations and traceability into the data flow from the start.
- Apply access control through metadata filtering wherever permissions differ.
- Keep retrieval quality and answer quality separately diagnosable.

## MDR Integration Rules
- **Optional & Non-Blocking:** MITRE ATT&CK RAG runs downstream of detection/correlation as a fault-tolerant enrichment stage; timeouts or outages must never block deterministic detection or risk scoring.
- **Evidence vs. Hypothesis Separation:** Context assembly and generation must separate `confirmed_observations`, `evidence_supported_interpretations`, `hypotheses`, and `missing_evidence`.
- **Tenant Isolation:** Enforce `tenant_id` (and knowledge-base visibility) via metadata filters prior to reranking and generation.


## Record for each significant decision
Context, options considered, choice and reason, trade-offs and risks, components affected, how it will be validated.

Details of each stage are in the stage skills (`document-processing`, `chunking-strategies`, `embedding-management`, `hybrid-retrieval`, `reranking`, `llm-integration`).
