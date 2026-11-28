---
description: Capture, structure, update, review, or approve WHAT is
  expected before architecture design decides HOW to build it.
agent: plan
---

Process the requirement request below:

**Input:** $ARGUMENTS

## Mode 1: Approve Existing Requirement (`approve <target>`)
If `$ARGUMENTS` starts with `approve` (e.g., `approve MVP`, `approve all`, or `approve REQ-001`):
1. Locate the matching requirement file(s) in `docs/requirements/`.
2. Verify that all open questions (`Q1`, `Q2`, ...) are resolved. If any unresolved open questions remain, **STOP** and list them for confirmation before marking approved.
3. Update the target requirement file(s):
   - Change **Status** to `APPROVED - PHASE 1 MVP` (if `approve MVP`) or `APPROVED - ALL PHASES` (if `approve all` / specific `REQ-XXX`).
   - Record **Gate 1 Approval** with the current date (`2026-11-18`).
4. Confirm **Gate 1** is locked and instruct the user that `/design` (Gate 2) is now unlocked.

## Mode 2: Capture, Update, or Review Requirement (Default)
If `$ARGUMENTS` is a new requirement, stakeholder feedback update, or gap review request:
1. Read `common_project_rules.md` and `docs/requirements/_TEMPLATE.md` (if present) plus existing files in `docs/requirements/` to avoid overlap or locate the target file being updated.
2. Structure or update the requirement strictly around **WHAT is expected**:
   - **Objective & User Value**
   - **Scope Classification** (Phase 1 Windows MVP vs. Phase 2+ Linux/macOS/Servers vs. Out of Scope)
   - **Affected Capabilities** (Endpoint Collection, Telemetry Ingestion & Normalization, Detection & Correlation, Threat Context Enrichment, Risk Scoring, Incident Management, Analyst Console)
   - **Functional Expectations** (numbered, testable `FR-1`, `FR-2`, ...)
   - **Operational Expectations** (latency, volume, retention, resilience, and degraded-mode SLAs)
   - **Acceptance Criteria** (Given/When/Then `AC-1`, `AC-2`, ...)
   - **Open Questions / Ambiguities** (`Q1`, `Q2`, ...)
3. Save new requirements to `docs/requirements/REQ-XXX-<slug>.md` (or update the referenced existing file) with status `DRAFT - AWAITING REQUIREMENT APPROVAL`.

## Guardrails (Strict "What vs. How" Separation)
- **Do** separate Phase 1 (Windows endpoints MVP) from Phase 2+ (Linux/macOS/servers) and explicit out-of-scope items.
- **Do NOT** repeat universal invariants already defined in `common_project_rules.md`.
- **Do NOT** prescribe *how* to implement it—never choose languages, databases, queues, API endpoints, JSON field names, or service boundaries (those belong to `/design` and `/contract`).
- **Gate 1 Stop:** Do not proceed to architecture or schemas. Stop and ask the user to resolve open questions, refine the draft if needed, and run `/requirement approve MVP` (or `/requirement approve all`) before running `/design`.
