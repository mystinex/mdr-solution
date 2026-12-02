# MDR Phase 1 (Windows MVP) — Implementation Approach & Execution Schedule

This README is the single entry point for **how** the Phase 1 (Windows MVP)
implementation plans are executed with **two AI-assisted resources**. Read this
first, then open the plan for the workstream you are assigned.

- **Scope:** Phase 1 Windows MVP only. Phase 2+ items remain deferred in the
  component plans.
- **Contract-first:** `contracts/` is the single source of truth. No plan may
  re-derive a schema. Changes go through `/contract`.
- **Gates:** Gate 1 (requirements), Gate 2 (architecture/ADRs), and Gate 3
  (contracts) are approved. Gate 3 is locked (`contracts/GATE3_READINESS.md`,
  2026-11-30). Only **O.5** (notification DDL/manifest drift) remains as a
  forward-only migration.
- **Runtime & tests:** hybrid Codespaces (Linux) + Windows VM environment in
  [`runtime-and-test-environment.md`](./runtime-and-test-environment.md).

---

## 1. Plan Inventory

| Workstream | Plan | Requirements | Owner |
| :--- | :--- | :--- | :--- |
| Platform foundation | [`platform-foundation-implementation-plan.md`](./platform-foundation-implementation-plan.md) | Cross-cutting (common_project_rules) | Joint |
| Synthetic generator | `synthetic-event-generation` skill + test harness | Cross-cutting | One owner |
| Agent + backend gateway | [`agent-gateway-implementation-plan.md`](./agent-gateway-implementation-plan.md) | AGT, BKD | One owner |
| Normalization (Silver -> Gold) | [`normalization-implementation-plan.md`](./normalization-implementation-plan.md) | NRM-001..011 | One owner |
| Event detection | [`event-detection-implementation-plan.md`](./event-detection-implementation-plan.md) | DET/COR/NRM | One owner |
| Risk scoring | [`riskscoring-implementation-plan.md`](./riskscoring-implementation-plan.md) | RSK-001..006 | One owner |
| RAG enrichment | [`rag-implementation-plan.md`](./rag-implementation-plan.md) | MIT-001..007 | One owner |
| Incident builder | [`incidentbuilder-implementation-plan.md`](./incidentbuilder-implementation-plan.md) | INC-001..009 | One owner |
| Notification | [`notification-implementation-plan.md`](./notification-implementation-plan.md) | NTF-001, 003..006 | One owner |
| Console (split) | [`console-ui-backend-layer-implementation-plan.md`](./console-ui-backend-layer-implementation-plan.md) | UI/API/IAM/INC | One owner |

**Console split:** Part A = Foundation (H0–H2) runs early; Part B = Experience
(H3–H6) runs later. See the Console plan's "Execution Split" section.

**Related review report:** [`contract-review-design-and-implementation-plan.md`](./contract-review-design-and-implementation-plan.md)
records the Gate 3 contract-vs-plan review, coverage matrix, and the O.5 hand-off.

---

## 2. Decisions (Approved)

| # | Decision |
| :-- | :--- |
| 1 | Normalization is a **standalone plan**, not merged into the gateway. |
| 2 | Normalization is **independent of the gateway**; scheduling is **detection-first**: Phase 1 A=Detection (synthetic Gold), B=Normalization (synthetic Silver); gateway later. |
| 3 | RAG is split: **R1–R8 core** early, **R9–R13 integration** later. RAG runs **after the Risk Scorer**; detection B12 becomes a placeholder; `risk_score` never depends on RAG. |
| 4 | A **platform foundation plan** (F0–F5) is executed in Phase 0 by both resources. |
| 5 | Console is split: **Foundation H0–H2 early**, **Experience H3–H6 later**; frontend starts against the OpenAPI mock after H0. |
| 6 | Both resources are **AI-assisted generalists**; one owner per plan; one plan in progress per person; human review of Rust/Windows/security-sensitive code. |
| 7 | **All blockers close in Phase 0**: G4 removes `classification_category` as a scoring source; severity casing, `origin_type=mixed` aggregation, and default weights/ranges are decided via `/design`/approved config; WS channel via `/contract`; O.5 migration drafted. |
| 8 | The **synthetic generator is incremental by seam** and has a single owner. |
| 9 | **Distributed tests + one cross-plan E2E owner**; every phase exits on schema validation, stage integration, and tenant isolation. |
| 10 | **Domain-owned tables/repositories**; **Console owns HTTP/WS endpoints, domain plans own services**; one migration reviewer. |

---

## 3. Execution Schedule (Two Resources)

| Phase | Resource A | Resource B | Exit criteria |
| :--- | :--- | :--- | :--- |
| **0 — Foundations** (both) | Foundation F0–F5: broker abstraction, config/schema loader, logging/OTel/metrics, DB repository base + migration runner, local PG/Redis/secret/Teams stubs, CI contract validation. Close blockers; draft O.5. | Synthetic generator v0: Silver + Gold + DetectionFinding for UC-01/UC-06; tenant A/B; duplicates, out-of-order, invalid; schema-validated in CI. | Env up; fixtures validate; blockers closed; foundation reusable by all plans. |
| **1 — Detection + Normalization** | Detection B1–B14 on synthetic Gold -> `mdr.findings.risk`. | Normalization N0–N6: consume `mdr.silver.ingest`, validate, OCSF-map, Gold envelope/provenance, unmapped/quarantine, emit `mdr.gold.detect`. | Both streams conform; stage tests; tenant isolation. |
| **2 — Risk + RAG core** | Risk RS-0..RS-6 -> `mdr.incidents.build`. | RAG R1–R8 + close pre-flight (circuit breaker/retry, eval set/thresholds, pgvector, KB/LLM access). | Reproducible `RiskAssessment`; RAG core emits conformant enrichment. |
| **3 — Incident + Gateway** | Incident IB-0..IB-6: persist, then publish `mdr.notifications.dispatch`; consume synthetic RAG envelope. | Gateway/agent H0–H6: WSS, registration, profile, policy, Silver process/ETW/log path; minimal buffer (H7 full buffer can spill). | Incident + dispatch conform; at least one real/synthetic Silver path; stage tests. |
| **4 — Notification core + Console foundation** | Notification N0–N8 on synthetic dispatch + N10 O.5 delta. | Console Foundation H0–H2: typed client, auth/MFA/RBAC/session, WS ticket/fleet read; UI screens on OpenAPI mock. | Notification pipeline works; auth/RBAC/WS; DDL conforms; UI renders on mock. |
| **5 — Notification surface + RAG integration + Console experience** | Notification N9–N11 (console API/WS/catch-up) + RAG R9–R13 integration. | Console Experience H3–H6: incident read/evidence, workflow, real UI. | Status visible; enrichment propagated; console reads incidents; WS/catch-up verified. |
| **6 — E2E hardening** (both) | Full path: Agent -> Gateway -> Normalization -> Detection -> Risk -> RAG -> Incident -> Notification -> Console for UC-01..06. | Cross-tenant isolation, retry/DLQ, performance, security, accessibility. | MVP acceptance. |

---

## 4. Workstream Rules

1. **One owner per plan; one plan in progress per person.** Do not split a plan
   across both resources unless its milestones are independent and the handoff is
   written down.
2. **Contract freeze after Phase 0.** Only bug-fix changes; anything else goes
   through `/contract` and updates fixtures.
3. **Migrations:** domain plans author forward-only deltas; a single designated
   reviewer serializes numbering and keeps `postgres-schema.manifest.json` in
   lock-step. Do not duplicate tables already in `db/migrations/0001_init.sql`.
4. **Domain table ownership:**
   - Foundation: migration runner/repositories base.
   - Gateway: `mdr.agents`, `mdr.devices`, enrollment/health.
   - Normalization: `mdr.gold_events`.
   - Detection: findings/content/quarantine/reprocessing.
   - Risk: `mdr.risk_scores`, `mdr.scoring_configs`, `mdr.evidence_dedup`, `mdr.risk_explanations`.
   - Incident: `mdr.incidents`, `incident_findings`, `incident_timeline`, `incident_audit_log`, `severity_mappings`.
   - Notification: `mdr.notifications`, `delivery_status`, `notification_preferences`, `channel_configurations`, `notification_audit_log`, `console_notification_log`.
   - Console: IAM/identity tables and read models; consumes domain repositories.
5. **Endpoint ownership:** Console owns HTTP/WS wiring; domain plans expose
   services. Retroactive-MITRE POST calls the Incident service; notification
   GET/dispatch calls the Notification service. One endpoint per contract operation.
6. **Seams:** downstream plans may start on synthetic fixtures from the generator.
   Swap to real producers at the phase exit; never reimplement an upstream stage.
7. **CI gates every phase:** schema/fixture validation, lint/type-check, unit and
   stage-integration tests, tenant-isolation checks.

---

## 5. Phase Exit Checklist (apply to every phase)

- [ ] Consumes only canonical contracts; no schema re-derivation.
- [ ] Emitted messages/payloads validate against their schemas in CI.
- [ ] Unit + stage-integration tests pass; lint/type-check/build clean.
- [ ] Tenant isolation verified for data, streams, cache, and logs.
- [ ] Structured JSON logs with `tenant_id`/`trace_id`/`event_id`; no secrets.
- [ ] Failure paths non-blocking where required; DLQ/retry verified.
- [ ] Synthetic fixtures added/updated for the new stage.
- [ ] Open decisions for the next phase are closed or explicitly deferred.

**Vertical slices:** after Phase 2 run one UC-01 `Gold -> Finding -> Risk` slice;
after Phase 4 run `... -> Incident -> Notification`; Phase 6 broadens to UC-01..06.

---

## 6. Risks & Mitigations

| Risk | Mitigation |
| :--- | :--- |
| Gateway is the largest workstream (Rust + Python, H0–H8) | Prioritize H0–H4 (Silver path) in Phase 3; use synthetic Silver/Gold; let H5–H8 spill into Phase 4. |
| RAG integration is late | Lock the enrichment contract in Phase 2; Incident consumes synthetic enrichment in Phase 3; Phase 5 swaps in real RAG. |
| Notification N9 depends on Console Foundation | Console H0–H2 is Phase 4, before N9 in Phase 5. |
| Contract drift mid-flight | Phase 0 contract freeze + CI fixture validation every phase. |
| AI-generated Rust/Windows/security code | Mandatory human review of FFI, service lifecycle, auth, tenant isolation, secret handling. |
| Two resources, no dedicated QA | Distributed tests + one E2E owner; synthetic harness reused across phases. |

---

## 7. How To Execute

1. Start with **Phase 0** using
   [`platform-foundation-implementation-plan.md`](./platform-foundation-implementation-plan.md)
   and the synthetic generator; close the blocker register.
2. For each phase, open only the two assigned plans, confirm the upstream seam
   exists (real or synthetic), then implement to the plan's milestones.
3. At phase exit, run the checklist in §5 and the cross-plan E2E owner validates
   the seam before the next phase starts.
4. Keep this README as the schedule of record; update it only when a decision or
   phase boundary changes.
