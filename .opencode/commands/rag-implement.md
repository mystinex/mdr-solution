---
description: Implement an approved MITRE ATT&CK RAG feature in the
  backend after verifying architecture, contracts, failure behavior, and
  evaluation acceptance criteria.
agent: rag-backend-engineer
---

Implement the approved RAG task below:

**Task:** $ARGUMENTS

## Mandatory Pre-Flight Gate (Stop If Any Item Is Missing)
Before modifying or creating any code, inspect `common_project_rules.md`,
`docs/`, and `contracts/` to verify that all four prerequisites exist:
1. **Approved Architecture Design:** An approved core (`@mdr-architect`)
   or RAG (`@rag-architect`) design covering component boundaries and
   data flow.
2. **Approved Contract / API Definitions:** Approved `@mdr-contract`
   schemas for RAG input context, structured output
   (`confirmed_observations`, `evidence_supported_interpretations`,
   `hypotheses`, `missing_evidence`, `knowledge_refs`), and API/stream
   envelopes.
3. **Explicit RAG Failure & Fallback Behavior:** Defined timeout,
   retry, circuit-breaker, and graceful-degradation behavior proving
   that RAG unavailability never blocks deterministic detection or risk
   scoring.
4. **Test & Evaluation Acceptance Criteria:** Concrete functional test
   cases (`rag-testing`) and retrieval/faithfulness quality thresholds
   (`rag-evaluation`).

> **Gate Rule:** If any of the 4 prerequisites above is missing or
> unapproved, **STOP immediately**, list the exact missing prerequisite(s),
> and ask the user to run `/rag-design`, `/design`, `/contract`, or
> `/rag-evaluate` first. Do not invent architecture or schemas.

## Implementation Workflow
1. Load the matching stack skill (`python`) and only
   the relevant RAG/MDR skills (`rag-architecture`, `document-processing`,
   `chunking-strategies`, `embedding-management`, `hybrid-retrieval`,
   `reranking`, `llm-integration`, `rag-testing`,
   `mdr-event-processing-pipeline`, `mdr-security-architecture`).
2. Keep changes minimal, modular, and strictly conformant to `contracts/`
   schemas, `tenant_id` metadata filtering, and citation traceability.
3. Add deterministic unit and integration tests (`rag-testing`) covering
   happy paths, empty/insufficient retrieval, prompt-injection isolation,
   and timeout/failure fallback.
4. Run local linting, static type checks, and test suites.

## Expected Output
1. **Prerequisites Verified** (links/paths to approved design, contract,
   failure spec, and acceptance criteria)
2. **Files Changed & Behavior Implemented**
3. **Tests Run & Actual Results** (lint, type-check, unit/integration
   test output)
4. **Handoff Notes for `@rag-evaluation-engineer`** (configuration,
   model/embedding versions, and metrics to benchmark via `/rag-evaluate`)
5. **Remaining Risks or Open Items**
