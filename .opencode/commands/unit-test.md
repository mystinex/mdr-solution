---
description: Invoke @unit-test-engineer (and @rag-evaluation-engineer
  for RAG quality) to run deterministic unit tests and RAG evaluations.
---

Create and execute unit, contract validation, and RAG quality checks for:

**Target:** $ARGUMENTS

## Instructions
1. Read `common_project_rules.md`, relevant `contracts/` fixtures, and recent changes made by `@backend-engineer`, `@rag-backend-engineer`, or `@frontend-engineer`.
2. Delegate unit and contract fixture testing to **`@unit-test-engineer`**:
   - Validate valid and invalid `mdr-contract` payload fixtures.
   - Assert core invariants: OCSF immutability, `tenant_id` isolation, UTC/clock-drift handling, five-stage template/map separation, non-blocking MITRE RAG fallback, three-way confidence/risk scoring separation, idempotency, and XSS-safe UI rendering.
   - Stub all external broker, DB, vector store, and LLM I/O.
3. If the target touches MITRE ATT&CK RAG ingestion, chunking, retrieval, reranking, or generation, also invoke **`@rag-evaluation-engineer`**:
   - Run baseline vs. candidate retrieval (`Recall@k`, `MRR`, `NDCG`) and answer faithfulness/citation checks against versioned evaluation datasets.
   - Verify separation of `confirmed_observations`, `evidence_supported_interpretations`, `hypotheses`, and `missing_evidence`.
4. Report pass/fail results, evaluation metrics, coverage summary, and any defects found in production code.
