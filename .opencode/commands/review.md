---
description: Perform a cross-agent architectural, contract, RAG quality,
  and security audit of current changes before release.
model: opencode/deepseek-v4.1-flash-free
---

Perform a comprehensive pre-merge gap audit and review of:

**Target:** $ARGUMENTS

## Review Checklist
1. Read `common_project_rules.md` and inspect modified files (`git status` / `git diff` or specified paths).
2. Run parallel audit passes across your specialist sub-agents:
   - **`@mdr-architect` (Two-Part Audit):**
     1. *Skill Conformance Check:* Verify every rule in the relevant `mdr-*` skills against actual repository files/diagrams, citing exact file paths as evidence or flagging missing/unverified items as a **GAP**.
     2. *First-Principles Risk Check:* Identify failure modes, scale bottlenecks, or edge-case risks not yet covered by existing skills.
   - **`@mdr-contract`:** Verify strict conformance to `contracts/` schemas, `snake_case`/UTC conventions, error envelopes, and absence of unapproved breaking changes.
   - **`@rag-architect` & `@rag-evaluation-engineer` (when RAG files are touched):** Verify ingestion vs. query separation, embedding version consistency, tenant metadata filtering, citation traceability, non-blocking fallback, evidence-vs-hypothesis separation, and absence of evaluation regressions.
   - **`@unit-test-engineer` / `@integration-test-engineer`:** Verify test coverage for new code paths, edge cases, and security/tenant-isolation invariants.
3. Synthesize findings into:
   - **Blockers (Must Fix):** Contract violations, skill-conformance gaps, tenant-isolation leaks, OCSF mutation, ungrounded RAG claims inflating risk scores, XSS risks, or failing tests.
   - **Warnings (Should Fix):** Maintainability, observability, or uncovered architectural edge cases.
   - **Approval Verdict:** `READY FOR RELEASE` or `CHANGES REQUIRED`.
