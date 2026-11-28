---
description: Implement approved features after Requirement, Architecture,
  and Contract approvals are complete.
agent: build
---

Implement the following approved feature or task:

**Target:** $ARGUMENTS

## Mandatory Three-Gate Check (Stop If Any Gate Is Missing)
Read `common_project_rules.md` and verify that **all three** approvals are recorded for the target scope:
1. **Approved Requirement** (`docs/requirements/` — confirms *what* the system must do)
2. **Approved Architecture** (`docs/architecture/` or `docs/adr/` — confirms *how* components interact)
3. **Approved Contract** (`contracts/` — confirms *what data and interfaces* are exchanged)

> **Gate Rule:** If any of the 3 approvals above is missing or unapproved, **STOP immediately**, identify the missing gate(s), and instruct the user to run `/requirement`, `/design`, or `/contract` first. Do not invent missing interfaces or schemas.

## Implementation Workflow
1. Delegate to the matching implementation sub-agent(s):
   - **`@windows-endpoint-agent`:** Rust Windows endpoint agent (Event Log/ETW, Bronze-to-Silver JSON, local buffer, Windows Service).
   - **`@backend-engineer`:** Core MDR backend services (Silver ingestion, Gold OCSF normalization, detection/correlation, Python+JSON risk scoring, Incident Builder, APIs).
   - **`@rag-backend-engineer`:** MITRE ATT&CK RAG ingestion, retrieval, reranking, and non-blocking generation.
   - **`@frontend-engineer`:** Analyst console UI and typed API/WebSocket client integration.
2. Ensure each implementation agent consumes canonical `contracts/` types, runs local lint/type-check/build verification, and hands off edge cases to `/test`.
