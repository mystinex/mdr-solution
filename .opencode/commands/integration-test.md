---
description: Invoke @integration-test-engineer to execute multi-service,
  Silver-to-Gold pipeline, broker, persistence, RAG, and tenant-isolation tests.
agent: integration-test-engineer
---

Design and run end-to-end integration tests for:

**Target:** $ARGUMENTS

## Instructions
1. Read `common_project_rules.md`, `@mdr-architect` / `@rag-architect` data-flow specs, and `contracts/` schemas.
2. Load the matching `python` / `javascript` skill plus relevant domain and RAG skills (`mdr-event-processing-pipeline`, `ocsf-normalization`, `mdr-messaging-architecture`, `mdr-data-persistence`, `mdr-security-architecture`, `rag-testing`).
3. Verify multi-component behavior across real dependencies (PostgreSQL, Redis Streams/Cache, Vector Store, REST/WebSocket APIs), specifically testing:
   - End-to-end Silver JSON $\rightarrow$ Gold OCSF flow (Silver ingestion -> Gold OCSF normalization -> pattern/correlation -> optional RAG -> Python+JSON risk score -> Incident Builder -> WebSocket push)
   - RAG indexing idempotency, citation resolution, metadata/tenant filtering, and graceful degradation when the RAG/LLM service times out or fails
   - At-least-once redelivery, idempotency deduplication, Redis TTL expiration, retry backoff, and DLQ routing
   - Cross-tenant isolation across PostgreSQL, Redis keys, vector indexes, WebSocket channels, and REST APIs
4. Execute the integration suite from a clean state, clean up test artifacts, and report results plus CI readiness notes for `@cicd-engineer`.
