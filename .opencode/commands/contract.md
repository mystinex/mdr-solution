---
description: Define, update, or approve WHAT data and interfaces are
  exchanged for Phase 1 MVP after Architecture Approval.
agent: mdr-contract
---

Process the contract request below:

**Target:** $ARGUMENTS

## Mode 1: Approve Existing Contracts (`approve <target>`)
If `$ARGUMENTS` starts with `approve` (e.g., `approve MVP`, `approve all`, or `approve <schema-or-domain>`):
1. Locate the matching schema definitions and fixtures in `docs/contracts/`.
2. Verify that all schema definitions have valid, full-enriched, and invalid edge-case JSON fixtures and zero unresolved open questions.
3. Update the contract status/changelog metadata to `APPROVED - PHASE 1 MVP` (or `APPROVED`) with the current date (`YYYY-MM-DD`).
4. Confirm **Gate 3** is locked and instruct the user that `/implement` (and `/rag-implement`) is now unlocked.

## Mode 2: Author or Revise Contracts (Default)
If `$ARGUMENTS` is a contract definition or revision request:
1. **Pre-Flight Check (Gates 1 & 2):** Read `common_project_rules.md` and verify that both an **approved requirement** (`docs/requirements/`) and an **approved architecture design** (`docs/architecture/` or `docs/adr/`) exist for this target. If either is missing or unapproved, **STOP** and ask the user to complete Gate 1 or Gate 2 first.
2. Load only the relevant skills (`mdr-contract-design`, `ocsf-normalization`, `mdr-event-processing-pipeline`, `mdr-messaging-architecture`, `mdr-security-architecture`).
3. Classify the change as **New**, **Non-Breaking (Additive)**, or **Breaking** (with migration notes), scoped strictly to **Phase 1 (MVP)** interfaces with clean Phase 2+ extensibility fields.
4. Author or update canonical schemas in `contracts/` (`silver/`, `gold/`, `pipeline/`, `api/`) and generate valid, full-enriched, and invalid JSON test fixtures in `contracts/fixtures/` with status `PROPOSED - AWAITING CONTRACT APPROVAL`.
5. **Gate 3 Stop:** Stop and ask the user to review the schemas/fixtures and run `/contract approve MVP` (or `/contract approve all`) before running `/implement`.
