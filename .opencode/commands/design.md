---
description: Design or approve HOW components interact (HLD + Technical
  Stack) holistically after Requirement Approval.
agent: plan
---

Process the architecture design request below:

**Target:** $ARGUMENTS

## Mode 1: Approve Existing Architecture (`approve <target>`)
If `$ARGUMENTS` starts with `approve` (e.g., `approve MVP`, `approve all`, or `approve <doc-or-ADR>`):
1. Locate the matching architecture doc(s) in `docs/architecture/` and/or ADRs in `docs/adr/`.
2. Verify that all architectural trade-offs, HLD flows, component technical stacks, and open questions are resolved. If any unresolved items remain, **STOP** and list them before marking approved.
3. Update the target document(s):
   - Change **Status** to `APPROVED - PHASE 1 MVP` (if `approve MVP`) or `APPROVED - ALL PHASES` (if `approve all` / specific doc).
   - Record **Gate 2 Approval** with the current date (`2026-11-18`).
4. Confirm **Gate 2** is locked and instruct the user that `/contract` (Gate 3) is now unlocked.

## Mode 2: Design Architecture — HLD & Technical Stack (Default)
If `$ARGUMENTS` is a design or impact-analysis request:
1. **Pre-Flight Check (Gate 1):** Read `common_project_rules.md` and verify an approved requirement exists in `docs/requirements/`. If missing or unapproved, **STOP** and ask the user to run `/requirement approve` first.
2. Delegate holistic architecture design to the appropriate architect sub-agent(s):
   - **`@mdr-architect`:** Designs platform services, Windows endpoint agent architecture (Bronze $\rightarrow$ Silver JSON), Silver-to-Gold normalization, detection/correlation, scoring, Incident Builder, notification service, frontend, persistence, and broker topology.
   - **`@rag-architect`:** Designs MITRE ATT&CK RAG ingestion, chunking, embeddings, hybrid retrieval, reranking, and non-blocking generation.
3. Structure every design document in `docs/architecture/` with:
   - **Holistic Scope & Phased Boundaries** (Phase 1 Windows MVP vs. Phase 2+ multi-OS/scale-out seams)
   - **High-Level Design (HLD)** (component boundaries, Mermaid sequence/data-flow diagrams, failure/retry/timeout/DLQ handling)
   - **Component Technical Stack Matrix** (explicit language/runtime, framework, storage/broker, key libraries, and protocol per component for Phase 1 MVP + Phase 2+ target)
   - **Key Trade-Offs & ADRs** (`docs/adr/`)
   - **Phase 1 Interface Handoff List** for `@mdr-contract`
4. Save documents with status `PROPOSED - AWAITING ARCHITECTURE APPROVAL`.
5. **Gate 2 Stop:** Stop and ask the user to review the HLD and technical stack and run `/design approve MVP` (or `/design approve all`) before running `/contract`.

3. Structure every design document in `docs/architecture/` with:
   - **Holistic Scope & Phased Boundaries** (Phase 1 Windows MVP vs. Phase 2+ multi-OS/scale-out seams)
   - **High-Level Design (HLD)** (component boundaries, Mermaid sequence/data-flow diagrams, failure/retry/timeout/DLQ handling)
   - **Component Technical Stack Matrix** (explicit language/runtime, framework, storage/broker, key libraries, and protocol per component)
   - **Architectural Qualities (Extensibility, High Availability & Sustainability):**
     - *Extensibility:* Trait/adapter seams for new OS collectors, message brokers, storage tiers, and detection rules
     - *High Availability & Resilience:* Stateless horizontal scaling, crash recovery, offline buffering, circuit breakers, and degraded-mode fallbacks
     - *Resource Sustainability:* Endpoint CPU/RAM/disk caps, batch compression, retention/TTL policies, and compute efficiency
   - **Key Trade-Offs & ADRs** (`docs/adr/`)
   - **Phase 1 Interface Handoff List** for `@mdr-contract`