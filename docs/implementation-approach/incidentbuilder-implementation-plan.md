# Incident Builder — Incremental Implementation Plan (Phase 1 MVP)

**Status:** APPROVED GATES / READY FOR IMPLEMENTATION (MVP).
**Owner:** `@backend-engineer` (core), with `@mdr-contract` (contracts/design delta), `@frontend-engineer` (workflow/query UI wiring), `@mdr-architect` (open items).
**Scope:** Unified Incident Builder (INC-001..009). Consumes scored `DetectionFinding` + `RiskAssessment`; builds/updates Gold incidents, lifecycle, severity, provenance, retroactive MITRE attribution, persistence and audit; publishes notification dispatch. Does **not** compute risk scores or deliver notifications.

---

## 0. Three-Gate Check (Mandatory)

| Gate | Artifact | Status |
| :--- | :--- | :--- |
| **Gate 1 — Requirements** | `docs/requirements/components/INC_Incident_Requirements.md` (INC-001..009) | APPROVED - ALL PHASES (2026-11-18 / 2026-11-25) |
| **Gate 2 — Architecture** | `docs/architecture/INC_Incident_Builder_Architecture.md` (v1.1); `docs/adr/ADR-0013-incident-builder-design-decisions.md` | APPROVED - ALL PHASES (Gate 2 2026-11-26) |
| **Gate 3 — Contracts** | `contracts/pipeline/incident.schema.json`, `consolidation-policy`, `incident-audit-log`, `false-positive-marking`, `retroactive-mitre-attribution`, `incident-notification-frame`, `contracts/api/openapi.json` | APPROVED - PHASE 1 MVP (`contracts/GATE3_READINESS.md`, 2026-11-30) |

If any gate is missing/unapproved, stop and run `/requirement`, `/design`, or `/contract` first. Do not invent schemas.

---

## 1. Scope & Boundaries

**In scope (MVP):**
- Consume one scored `DetectionFinding` contract (single or correlated; tolerate `mixed`/`non_mitre`).
- Group/deduplicate into unified Gold incidents; attach findings; avoid duplicates.
- Incident content: title/summary, affected device/user, findings, risk/severity, MITRE, timeline, confirmed-vs-inferred.
- Full lifecycle `new -> open -> investigating -> resolved -> closed`; assignment; notes/comments; resolution/closure; false positive; reopen.
- Severity derived from configurable versioned risk-score ranges; severity changes audited separately from `risk_score`.
- Classification provenance: automated `rag_suggested_techniques[]` vs analyst `confirmed_mitre_techniques[]`.
- Retroactive MITRE attribution (additive, immutable audit, preserves original classification/history).
- Persistence in PostgreSQL + append-only incident audit.
- Publish `mdr.notifications.dispatch` **after** persistence.

**Out of scope (handed off):**
- Risk score computation -> `riskscoring-implementation-plan.md`.
- Teams delivery / prefs / throttle / dedup -> `notification-implementation-plan.md`.
- Query/search/export and workflow HTTP endpoints -> Console plan (`console-ui-backend-layer-implementation-plan.md` H3/H4). This plan persists state and audit only.

**Boundaries:** `ocsf_event` immutable; never re-run detection, correlation, RAG, or scoring. Notification is a best-effort side effect.

---

## 2. Dependencies

| Dependency | Provided by | Used in |
| :--- | :--- | :--- |
| `RiskAssessment` on `mdr.incidents.build` (`cg.incident-builder`) | `riskscoring-implementation-plan.md` (RS-6) | IB-1 |
| `DetectionFinding` v0.2.0 (+ `enrichment_status`, `rag_suggested_techniques`) | `event-detection-implementation-plan.md`, `rag-implementation-plan.md` | IB-1, IB-2 |
| PostgreSQL `0001_init.sql` tables `mdr.incidents`, `mdr.incident_findings`, `mdr.incident_timeline`, `mdr.incident_audit_log`, `mdr.severity_mappings` | `db/migrations/0001_init.sql` | IB-2..IB-5 |
| `mdr.notifications.dispatch` + `cg.notification-dispatch`; `mdr.dlq` | `redis-key-layout`, `notification-implementation-plan.md` | IB-6 |
| Console REST/wiring for workflow + retroactive tagging endpoints | `console-ui-backend-layer-implementation-plan.md` H4 | IB-3, IB-4 |
| Redis namespaces (idempotency) + observability baseline | common_project_rules §2.7 | all |

---

## 3. Milestones (`IB-0` - `IB-6`)

### IB-0 — Contract Foundation & Handoff Contracts
**Owner:** `@mdr-contract` (verify) + `@backend-engineer`.
- Confirm Gate 3 locked; consume canonical schemas only; do **not** author new ones.
- Confirm severity enum casing (`severityName`), and resolve `origin_type= mixed` aggregation semantics (max vs configured bounded policy) with `@mdr-architect`/`@mdr-contract`.
- Confirm consolidation-policy defaults (time window, max events, timeout, duplicate threshold, clock-drift tolerance) as approved config.
- Add CI fixture validation for `contracts/fixtures/pipeline/incident*`, `retroactive-mitre-attribution`, `false-positive-marking`, `consolidation-policy`.
- **Req:** INC-001, INC-008.
- **Contracts:** `incident`, `consolidation-policy`, `incident-audit-log`, `false-positive-marking`, `retroactive-mitre-attribution`, `incident-notification-frame`, `common/definitions`.
- **Acceptance:** Contracts confirmed; open semantics resolved/deferred; fixtures validate.

### IB-1 — RiskAssessment Consumer & Incident Grouping (INC-001, INC-002)
**Owner:** `@backend-engineer`.
- Consume **`mdr.incidents.build`** (consumer group **`cg.incident-builder`**) via broker-agnostic `MessageBroker` with `tenant_id` scoping, `SET NX EX` idempotency, post-persistence ack.
- Group/deduplicate within active windows keyed by `tenant_id`, `primary_device_id`, correlation/pattern group keys using `consolidation-policy`; attach to open incident or create new Gold incident.
- Use `event_id` uniqueness/idempotency to prevent duplicate incidents for the same ongoing activity; never re-run upstream stages.
- Handle all approved `origin_type` values (`single_pattern`, `correlated_sequence`, `mixed`, `non_mitre`).
- Unit tests: new incident, duplicate suppression, multi-finding grouping, closed-incident reopen/new rules, each origin type, replay idempotency, tenant isolation.
- **Req:** INC-001, INC-002 AC-1/2/8.
- **Contracts:** `incident`, `consolidation-policy`, `detection-finding`, `risk/risk-assessment`, `messaging/messaging-envelope`.
- **Acceptance:** Related findings consolidate into unified incidents without duplicate alerts.

### IB-2 — Incident Content, Severity & Provenance (INC-002, INC-008)
**Owner:** `@backend-engineer`.
- Generate deterministic title/summary from detection events; include affected device/user, findings (`incidentFindingRef` with per-finding `enrichment_status`), risk/severity, recommended context.
- Derive severity from configurable risk-score ranges; record `severity_mapping_version`; record severity changes in history separately from `risk_score`.
- Preserve `classification_category`/`classification_reason`; attach automated `rag_suggested_techniques[]` (from RAG `citations`/`knowledge_refs`) without overwriting original classification.
- Build chronological `timeline[]`; distinguish confirmed evidence from inferred context.
- Unit tests: summary generation, affected entity mapping, severity mapping version, provenance, timeline ordering, missing-info tolerance.
- **Req:** INC-002, INC-008.
- **Contracts:** `incident`, `detection-finding`, `risk/risk-assessment`, `rag/rag-output-envelope`, `incident-notification-frame`.
- **Acceptance:** Incidents carry sufficient context with correct severity mapping and provenance.

### IB-3 — Lifecycle, Assignment & Collaboration (INC-004, INC-005, INC-006)
**Owner:** `@backend-engineer` (domain) + `@frontend-engineer` (UI wiring via Console plan).
- Enforce lifecycle transitions `new -> open -> investigating -> resolved -> closed`; record each transition (actor + UTC timestamp) in audit/history.
- Assignment/reassignment to user/team (tenant-scoped); record assignment changes.
- Investigation notes/comments with author + timestamp.
- Resolution details + closure reason; false-positive marking with rationale (retained for tuning); reopen resolved/closed incidents; preserve evidence (no destructive deletion).
- Tests: valid/invalid transitions, notes, assignment audit, FP rationale, reopen, evidence preservation.
- **Req:** INC-004, INC-005, INC-006.
- **Contracts:** `incident`, `incident-audit-log`, `false-positive-marking`.
- **Acceptance:** Full lifecycle, collaboration, and outcome handling are correct, authorized, and audited.

### IB-4 — Retroactive MITRE Attribution (INC-009)
**Owner:** `@backend-engineer` (service) + `@frontend-engineer`/Console plan (endpoint/UI).
- Implement domain service for `POST /api/v1/incidents/{incident_id}/mitre-attributions` using `retroactive-mitre-attribution-request`.
- Validate ATT&CK technique IDs + rationale; add to `confirmed_mitre_techniques[]` **additively**; never overwrite `rag_suggested_techniques[]` or historical `risk_score`.
- Append immutable `retroactive_mitre_tag` audit entry (actor, timestamp, rationale, before/after hashes); preserve `classification_history`; set new classification to `mitre_attack` while retaining original history.
- Return `retroactive-mitre-attribution-response` via Console plan wiring.
- Tests: valid tagging, malformed IDs, idempotent replay, audit entry + classification preservation, RBAC, tenant isolation.
- **Req:** INC-009.
- **Contracts:** `api/retroactive-mitre-attribution-request`/`response`, `pipeline/retroactive-mitre-attribution`, `pipeline/incident-audit-log`, `pipeline/incident`.
- **Acceptance:** Analysts attach confirmed techniques with immutable audit and preserved original classification.

### IB-5 — Persistence & Immutable Audit (INC-003)
**Owner:** `@backend-engineer`.
- Apply `0001_init.sql` (incident tables already exist); add **forward-only delta only** for genuine drift; keep `postgres-schema.manifest.json` in lock-step.
- Implement async SQLAlchemy/`asyncpg` repositories for incidents, findings, timeline, severity mappings, audit; `tenant_id` leading composite indexes; parameterized queries.
- Append-only `mdr.incident_audit_log` with `before_hash`/`after_hash`, `prev_hash`/`entry_hash`, operator, action, UTC timestamp; no UPDATE/DELETE.
- Enforce tenant isolation on every query; support filtering indexes for Console query (status/severity/risk/device/user/time) without owning the API.
- Tests: repository round-trips, audit immutability, tenant-isolation queries, concurrency/optimistic-concurrency support (`etag`).
- **Req:** INC-003, INC-007 (persistence/index support), common_project_rules §2.7.
- **Contracts:** `persistence/postgres-schema` + manifest, `incident`, `incident-audit-log`.
- **Acceptance:** Incidents/findings/timeline/severity/audit persist transactionally and immutably; queries stay tenant-scoped.

### IB-6 — Notification Handoff & End-to-End Integration
**Owner:** `@backend-engineer` + `@integration-test-engineer`.
- After incident persistence, publish `incident_created`/`incident_updated`/`incident_escalated` envelopes to **`mdr.notifications.dispatch`** (`contracts/messaging/messaging-envelope.schema.json`); emit `incident-notification-frame` for WS.
- Route permanently failed publishes to `mdr.dlq`; notification failure never blocks incident creation.
- Integration tests: scored finding -> incident -> persist -> dispatch; non-blocking notification failure; duplicate replay; cross-tenant isolation across PG/Redis/streams; UC-01..UC-06 regression producing verifiable incidents.
- **Req:** INC-001, INC-002, INC-003, INC-009, NTF-004 AC-4.
- **Contracts:** `incident`, `incident-notification-frame`, `messaging/messaging-envelope`, `pipeline/dlq-envelope`, `persistence/redis-key-layout`.
- **Acceptance:** Incidents persist then dispatch; end-to-end and tenant-isolation tests pass.

---

## 4. Contract -> Milestone Map

| Contract | Milestone(s) |
| :--- | :--- |
| `contracts/pipeline/incident.schema.json` | IB-0..IB-6 |
| `contracts/pipeline/consolidation-policy.schema.json` | IB-0, IB-1 |
| `contracts/pipeline/incident-audit-log.schema.json` | IB-0, IB-3, IB-4, IB-5 |
| `contracts/pipeline/false-positive-marking.schema.json` | IB-0, IB-3 |
| `contracts/pipeline/retroactive-mitre-attribution.schema.json` | IB-0, IB-4 |
| `contracts/pipeline/incident-notification-frame.schema.json` | IB-2, IB-6 |
| `contracts/pipeline/detection-finding.schema.json` | IB-1, IB-2 |
| `contracts/pipeline/risk/risk-assessment.schema.json` | IB-1, IB-2 |
| `contracts/pipeline/rag/rag-output-envelope.schema.json` | IB-2 |
| `contracts/api/retroactive-mitre-attribution-request.schema.json` | IB-4 |
| `contracts/api/retroactive-mitre-attribution-response.schema.json` | IB-4 |
| `contracts/messaging/messaging-envelope.schema.json` | IB-1, IB-6 |
| `contracts/pipeline/dlq-envelope.schema.json` | IB-6 |
| `contracts/persistence/postgres-schema.schema.json` + manifest | IB-5 |
| `contracts/persistence/redis-key-layout.schema.json` | IB-1, IB-5, IB-6 |

---

## 5. Prerequisites

- [ ] Gates 1-3 approved.
- [ ] `origin_type=mixed` aggregation and consolidation-policy defaults resolved/deferred.
- [ ] `RiskAssessment` production live on `mdr.incidents.build`.
- [ ] PostgreSQL reachable; `0001_init.sql` applied (incident tables present).
- [ ] Redis + AOF; `cg.incident-builder`; canonical idempotency/streams.
- [ ] Console plan H4 wiring available for workflow/retroactive endpoints.
- [ ] Observability baseline; no hardcoded secrets.

---

## 6. Acceptance Traceability

| Milestone | Requirements | Key AC | Contracts |
| :--- | :--- | :--- | :--- |
| IB-0 | INC-001, INC-008 | Contracts confirmed; defaults | incident, consolidation-policy |
| IB-1 | INC-001, INC-002 AC-1/2/8 | Unified grouping; dedup; all origins | incident, consolidation-policy |
| IB-2 | INC-002, INC-008 | Context; severity mapping version; provenance | incident, risk-assessment |
| IB-3 | INC-004, INC-005, INC-006 | Lifecycle; notes; FP; reopen | incident, audit, false-positive |
| IB-4 | INC-009 | Additive confirmed techniques + audit | retroactive, incident-audit-log |
| IB-5 | INC-003, INC-007 (persistence) | Immutable audit; tenant-scoped persistence | postgres-schema |
| IB-6 | INC-001/002/003/009, NTF-004 AC-4 | Persist-then-dispatch; E2E isolation | messaging, incident-notification-frame |

**DoD:** builds + lint + type-check clean; consumes only listed contracts; structured logs with `tenant_id`/`trace_id`/`event_id`; `ocsf_event` unchanged; do not mutate upstream findings/scores; audit append-only; notification failure non-blocking.

---

## 7. Test Strategy

- **Golden:** `contracts/fixtures/pipeline/incident*`, `incident-audit-log`, `retroactive-mitre-attribution`, `false-positive-marking`, `consolidation-policy`; UC-01..UC-06 incident fixtures (finalize here/H7 regression).
- **Unit:** grouping/dedup; origin types; lifecycle transitions; notes; FP rationale; reopen; severity mapping version; provenance; retroactive tagging; audit hash chain; tenant isolation.
- **Integration:** scored finding -> incident -> persist -> dispatch; duplicate replay; RAG-unavailable incident creation; non-blocking notification failure; cross-tenant isolation; concurrency (`etag`/optimistic).
- **Failure/DLQ:** upstream unavailable -> retry/DLQ; invalid transition -> reject; tenant mismatch -> reject + audit; publish failure -> `mdr.dlq`.

---

## 8. Failure Modes & Degraded Behavior

| Scenario | Behavior |
| :--- | :--- |
| RAG unavailable/timeout | Create incident; `enrichment_status` set; suggestions empty; no blocking |
| `mitre_mapping_confidence` = 0/null | Score/severity from deterministic inputs only |
| Correlation window timeout | Create incident with partial findings; note completion |
| PostgreSQL unavailable | Defer; retry; DLQ on permanent failure |
| Risk Scorer unavailable | Incident cannot be created (deterministic risk required); retry/DLQ |
| Notification publish failure | Incident persists; DLQ; non-blocking |
| Tenant isolation violation | Reject at ingress; audit; no cross-tenant |

---

## 9. Common Project Rules Compliance

- §2.1: Gold-only; `ocsf_event` immutable; incident outputs in incident/pipeline fields.
- §2.2: UTC; propagate `tenant_id`/`agent_id`/`device_id`/`event_id`/`trace_id`/`idempotency_key`.
- §2.3: downstream of detection/correlation; no reimplementation.
- §2.4: RAG optional/non-blocking; `enrichment_status` propagated.
- §2.5: severity from deterministic score; MITRE confidence informs but never overrides.
- §2.6: single `DetectionFinding`; unified pipeline; retroactive MITRE additive + audited.
- §2.7: broker-agnostic with at-least-once/idempotency/DLQ; PG SoR; tenant isolation; audit separate from telemetry.

---

## 10. Design Decisions (ADR-0013)

| # | Decision | Chosen |
| :--- | :--- | :--- |
| D1 | Incident input | Single `DetectionFinding` + `origin_type` |
| D2 | Enrichment status | Always propagated; non-blocking |
| D3 | Re-run pipelines | Never (snapshot semantics) |
| D4 | Completion policy | Configurable for correlated sequences |
| D5 | Severity | Configurable versioned ranges |
| D6 | FP vs duplicate | Distinct concepts, separate audit |
| D7 | Audit | Append-only, before/after hashes |
| D8 | Lifecycle | Fixed enum with enforced transitions |
| D9 | Tenant isolation | App-level `tenant_id` leading keys |
| D10 | Retroactive MITRE | Separate audited confirmed list |

---

## 11. Open Items & Handoffs

1. **`origin_type=mixed` aggregation:** define incident risk/severity aggregation.
2. **Consolidation defaults:** commit approved default window/max-events/timeout/duplicate/clock-drift.
3. **Severity casing:** implement to `severityName` enum; document mapping.
4. **Handoffs:** consumes `RiskAssessment` from risk plan; publishes `mdr.notifications.dispatch` to notification plan; query/search/export + workflow/retroactive HTTP endpoints owned by Console plan H3/H4.

---

## 12. Deferred (Phase 2+)

- MSP multi-tenant incident views; per-tenant severity overrides; auto-escalation.
- Advanced correlation (ordering/clock-drift across regions; configurable group keys).
- SLA tracking / auto-escalation; AI-assisted (non-authoritative) severity suggestion.
- RLS; cross-region replication; Kafka/Event Hubs migration.
