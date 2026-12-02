# Risk Scoring — Incremental Implementation Plan (Phase 1 MVP)

**Status:** APPROVED GATES / READY FOR IMPLEMENTATION (MVP).
**Owner:** `@backend-engineer` (core), with `@mdr-contract` (contracts/design delta) and `@mdr-architect` (open items).
**Scope:** Deterministic risk scoring (RSK-001..006). Consumes `DetectionFinding` + optional RAG context; emits `RiskAssessment`, explanation, dedup state, and config-version records. Does **not** build incidents or send notifications.

---

## 0. Three-Gate Check (Mandatory)

| Gate | Artifact | Status |
| :--- | :--- | :--- |
| **Gate 1 — Requirements** | `docs/requirements/components/RSK_Risk_Scoring_Requirements.md` (RSK-001..006) | APPROVED - ALL PHASES (2026-11-18 / 2026-11-25) |
| **Gate 2 — Architecture** | `docs/architecture/RSK_Risk_Scoring_Architecture.md` (v1.1); `docs/adr/ADR-0016-risk-scoring-design-decisions.md` | APPROVED - ALL PHASES (Gate 2 2026-11-26) |
| **Gate 3 — Contracts** | `contracts/pipeline/risk/*`, `contracts/pipeline/detection-finding.schema.json`, `contracts/pipeline/rag/rag-output-envelope.schema.json`, `contracts/persistence/redis-key-layout.schema.json` | APPROVED - PHASE 1 MVP (`contracts/GATE3_READINESS.md`, 2026-11-30) |

If any gate is missing/unapproved, stop and run `/requirement`, `/design`, or `/contract` first. Do not invent schemas.

---

## 1. Scope & Boundaries

**In scope (MVP):**
- Deterministic Python scoring driven by versioned JSON config (`scoring-config`).
- Risk score 0-100; severity derived from configurable ranges; `config_version` recorded.
- Evidence deduplication within a risk-assessment window (RSK-002).
- Structured explanation with per-factor contributions + evidence refs (RSK-003).
- Confidence separation: `detection_confidence` / `mitre_mapping_confidence` (nullable) / `risk_score` / `severity` (RSK-004).
- Config validation, activation/rollback, immutable audit, tenant isolation (RSK-005).
- Non-MITRE neutrality: classification recorded for traceability only (RSK-006).
- Non-blocking RAG handling; LLM never computes authoritative score.

**Out of scope (handed off):**
- Incident grouping/lifecycle/audit -> `incidentbuilder-implementation-plan.md`.
- Notification delivery -> `notification-implementation-plan.md`.
- Detection/correlation/RAG execution -> upstream plans.

**Boundaries:** `ocsf_event` immutable; all outputs live in `pipeline_context`/risk records. Risk Scorer never re-runs detection, correlation, RAG, or incident building.

---

## 2. Dependencies

| Dependency | Provided by | Used in |
| :--- | :--- | :--- |
| `DetectionFinding` v0.2.0 (`origin_type`, confidence, `enrichment_status`, classification) | `event-detection-implementation-plan.md` (B8-B13) | RS-1 |
| Non-blocking RAG `enrichment_status` / `rag_suggested_techniques` | `rag-implementation-plan.md` (R2, R8-R10) | RS-1 |
| `mdr.findings.risk` stream + `cg.risk-scoring`; `mdr.incidents.build` + `cg.incident-builder` | `contracts/persistence/redis-key-layout.schema.json` | RS-1, RS-6 |
| PostgreSQL `0001_init.sql` tables `mdr.risk_scores`, `mdr.scoring_configs`, `mdr.evidence_dedup`, `mdr.risk_explanations` | `db/migrations/0001_init.sql` | RS-3, RS-5, RS-6 |
| Redis AOF + canonical `idempotency`/`config_cache` namespaces | `redis-key-layout`, ADR-0007/0022 | RS-1, RS-3, RS-5 |
| Secret-free config + observability baseline | common_project_rules §2.7 | all |

**Downstream:** incident builder consumes the `RiskAssessment` emitted to `mdr.incidents.build`.

---

## 3. Milestones (`RS-0` - `RS-6`)

### RS-0 — Contract & Scoring-Configuration Foundation
**Owner:** `@mdr-contract` (verify) + `@backend-engineer`.
- Confirm Gate 3 locked; do **not** author/regenerate schemas.
- Implement JSON schema loader/validator for `scoring-config`; add versioned instances under `configs/risk-scoring/` (platform default + optional tenant override where `allow_tenant_override` is true). Commit approved default weights and severity ranges.
- Resolve open item G4: `scoring-config.factors[].source` currently allows `classification_category`, which conflicts with RSK-006 (classification must not be a score input). Raise `/contract` delta to remove/rescope it and confirm how `correlation multiplicity`/privilege context is represented (or defer).
- Confirm severity enum casing (`severityName`: `Informational`..`Fatal`) and the mapping to architecture lowercase.
- Add CI fixture validation for `contracts/fixtures/pipeline/risk/**`.
- **Req:** RSK-005 AC-3/4.
- **Contracts:** `risk/scoring-config`, `risk/risk-assessment`, `risk/confidence-separation`, `risk/evidence-dedup`, `risk/risk-explanation`, `risk/config-version-transition`, `risk/tenant-isolation-filter`, `common/definitions`.
- **Acceptance:** Config instances validate; defaults committed; G4 resolved or explicitly deferred with recorded decision.

### RS-1 — Finding Consumer & Non-Blocking RAG Merge
**Owner:** `@backend-engineer`.
- Consume **`mdr.findings.risk`** (consumer group **`cg.risk-scoring`**) via broker-agnostic `MessageBroker`, with `tenant_id` scoping, `SET NX EX` idempotency (`tenant:{tenant_id}:idem:{stage}:{key}`), post-persistence ack.
- Consume `DetectionFinding` with `origin_type` (`single_pattern`/`correlated_sequence`; tolerate `mixed`/`non_mitre`) and optional RAG enrichment.
- Handle `enrichment_status` `unavailable`/`timeout`/null gracefully; never block or fail scoring; never feed hypotheses into score.
- Unit tests: both origins, missing/timed-out RAG, replay idempotency, cross-tenant filtering.
- **Req:** RSK-001, RSK-004 AC-4, MIT-004.
- **Contracts:** `pipeline/detection-finding`, `pipeline/rag/rag-output-envelope` (downstream boundary), `messaging/messaging-envelope`, `persistence/redis-key-layout`.
- **Acceptance:** Findings consumed idempotently regardless of RAG availability; no cross-tenant leakage.

### RS-2 — Deterministic Scoring Core (RSK-001, RSK-004, RSK-006)
**Owner:** `@backend-engineer`.
- Pure deterministic computation from the active `scoring-config` (no LLM authority).
- Evaluate approved factors only (e.g. detection severity, `detection_confidence`, `asset_criticality`, bounded `mitre_mapping_confidence`); **do not** score from `classification_category` pending G4.
- Produce `risk_score` 0-100 and `severity` via `severity_ranges`; record `config_version`.
- Confidence separation: keep `detection_confidence`, `mitre_mapping_confidence` (nullable), `risk_score`, `severity`, `classification_category` distinct.
- Non-MITRE: record `classification_category`/`classification_reason` for traceability; score deterministically from evidence; bounded MITRE factors explained.
- Emit `factors[{name, weight, value, reason}]`.
- Unit tests: determinism, range/threshold boundaries, confidence separation, non-MITRE neutrality, hypothesis isolation.
- **Req:** RSK-001, RSK-004, RSK-006.
- **Contracts:** `risk/scoring-config`, `risk/risk-assessment`, `risk/confidence-separation`.
- **Acceptance:** Identical inputs + config version -> identical `risk_score`/`severity`/`factors[]`; RAG never inflates.

### RS-3 — Evidence Deduplication (RSK-002)
**Owner:** `@backend-engineer`.
- Identify duplicate evidence within `dedup_window_seconds`; count same evidence once; preserve original evidence refs; never treat distinct activities as duplicates.
- Use Redis `SET NX EX` for window claims plus PostgreSQL `mdr.evidence_dedup` backstop; key/hash per `tenant_id + threat_key + classification_category + device_id` (tenant-scoped).
- Represent dedup state per `evidence-dedup` contract; note potential over-count on dedup failure.
- Tests: duplicate suppressed, distinct preserved, window expiry, Redis-loss DB backstop, tenant isolation.
- **Req:** RSK-002.
- **Contracts:** `risk/evidence-dedup`, `persistence/redis-key-layout`, `risk/tenant-isolation-filter`.
- **Acceptance:** Duplicate evidence never inflates score; traceability preserved.

### RS-4 — Explanation & Confidence Output (RSK-003, RSK-004)
**Owner:** `@backend-engineer`.
- Assemble and persist `RiskExplanation` (summary, factor explanations, evidence refs, classification, `config_version`) traceable to the score.
- Emit `confidence-separation` explicitly (`rag_excluded_from_risk` invariant true).
- No LLM-generated narrative; deterministic text from factors.
- Tests: factor -> evidence -> score traceability; explanation available alongside score; distinct confidence fields.
- **Req:** RSK-003, RSK-004 AC-1/2/3/5/6.
- **Contracts:** `risk/risk-explanation`, `risk/confidence-separation`, `risk/risk-assessment`.
- **Acceptance:** Every score has a structured, traceable explanation; concepts remain distinguishable.

### RS-5 — Scoring-Configuration Governance (RSK-005)
**Owner:** `@backend-engineer`.
- Validate config before activation (schema, weight/ranges coverage 0-100, factor refs, tenant isolation); reject invalid and retain prior active version.
- Assign `config_version`; retain prior versions; record `config-version-transition` (`pending`/`active`/`deprecated`) with `audit_ref`.
- Write immutable audit entry on change (before/after hashes, operator, timestamp), separate from operational telemetry.
- Tenant-specific overrides must not affect other tenants; support last-known-active fallback.
- Tests: activation/rollback, invalid config rejection, version retention, audit emission, tenant isolation, fallback.
- **Req:** RSK-005.
- **Contracts:** `risk/scoring-config`, `risk/config-version-transition`, `risk/tenant-isolation-filter`, `persistence/redis-key-layout`.
- **Acceptance:** Configurable, versioned, validated, auditable scoring; reproducible scores.

### RS-6 — Persistence & Incident Handoff
**Owner:** `@backend-engineer`.
- Implement async SQLAlchemy/`asyncpg` repositories for `mdr.risk_scores`, `mdr.scoring_configs`, `mdr.evidence_dedup`, `mdr.risk_explanations` (tables already exist; add forward-only delta only for drift); `tenant_id` leading indexes; parameterized queries.
- Persist transactionally, then acknowledge stream; emit/publish `RiskAssessment` to **`mdr.incidents.build`** (consumer group `cg.incident-builder`) after persistence.
- Publish failed items to `mdr.dlq` on permanent failure per messaging policy.
- Tests: repository round-trips, tenant isolation, restart/retry, DLQ, handoff contract conformance.
- **Req:** RSK-001 AC-6, RSK-005, common_project_rules §2.7.
- **Contracts:** `persistence/postgres-schema` + manifest, `pipeline/risk/risk-assessment`, `messaging/messaging-envelope`, `pipeline/dlq-envelope`.
- **Acceptance:** Scores/dedup/explanations/configs persist with reprocessability; incident builder receives conformant `RiskAssessment`.

---

## 4. Contract -> Milestone Map

| Contract | Milestone(s) |
| :--- | :--- |
| `contracts/pipeline/risk/risk-assessment.schema.json` | RS-0, RS-2, RS-4, RS-6 |
| `contracts/pipeline/risk/scoring-config.schema.json` | RS-0, RS-2, RS-5 |
| `contracts/pipeline/risk/evidence-dedup.schema.json` | RS-3 |
| `contracts/pipeline/risk/risk-explanation.schema.json` | RS-4 |
| `contracts/pipeline/risk/confidence-separation.schema.json` | RS-2, RS-4 |
| `contracts/pipeline/risk/config-version-transition.schema.json` | RS-5, RS-6 |
| `contracts/pipeline/risk/tenant-isolation-filter.schema.json` | RS-3, RS-5 |
| `contracts/pipeline/detection-finding.schema.json` | RS-1 |
| `contracts/pipeline/rag/rag-output-envelope.schema.json` | RS-1 |
| `contracts/messaging/messaging-envelope.schema.json` | RS-1, RS-6 |
| `contracts/pipeline/dlq-envelope.schema.json` | RS-6 |
| `contracts/persistence/redis-key-layout.schema.json` | RS-1, RS-3, RS-5 |
| `contracts/persistence/postgres-schema.schema.json` + manifest | RS-6 |

---

## 5. Prerequisites

- [ ] Gates 1-3 approved.
- [ ] G4 scoring-config conflict and severity casing resolved/deferred via `/contract`.
- [ ] Default scoring weights + severity ranges committed as approved config instances.
- [ ] PostgreSQL reachable; `0001_init.sql` applied (risk tables present).
- [ ] Redis reachable with AOF; `cg.risk-scoring`/`cg.incident-builder`; canonical namespaces.
- [ ] Upstream `DetectionFinding` production live on `mdr.findings.risk`; RAG non-blocking.
- [ ] Observability baseline (structlog/OTel/Prometheus); no hardcoded secrets.

---

## 6. Acceptance Traceability

| Milestone | Requirements | Key AC | Contracts |
| :--- | :--- | :--- | :--- |
| RS-0 | RSK-005 AC-3/4 | Validated versioned config | scoring-config, risk fixtures |
| RS-1 | RSK-001, RSK-004 AC-4, MIT-004 | Non-blocking RAG; idempotent consume | detection-finding, rag-output |
| RS-2 | RSK-001, RSK-004, RSK-006 | Deterministic score; confidence separation; non-MITRE neutrality | risk-assessment, confidence-separation |
| RS-3 | RSK-002 | Duplicate evidence counted once | evidence-dedup |
| RS-4 | RSK-003, RSK-004 | Traceable explanation | risk-explanation |
| RS-5 | RSK-005 | Validate/activate/rollback + audit + isolation | scoring-config, config-version-transition |
| RS-6 | RSK-001 AC-6, RSK-005 | Persist + handoff + DLQ | postgres-schema, messaging |

**DoD:** builds + lint + type-check clean; consumes only listed contracts; structured logs with `tenant_id`/`trace_id`/`event_id`; `ocsf_event` unchanged; payloads validate against schemas; failures non-blocking; audit separate from telemetry.

---

## 7. Test Strategy

- **Golden:** `contracts/fixtures/pipeline/risk/**` (all seven risk schemas) validated in CI.
- **Unit:** determinism; boundaries; dedup; explanation traceability; confidence separation; non-MITRE; config validation/transition; severity ordering (`Unknown` < `Informational`; `Other` last; `Informational`<`Low`<`Medium`<`High`<`Critical`<`Fatal`).
- **Integration:** detection finding (with/without RAG) -> score -> persist -> `mdr.incidents.build`; RAG timeout/unavailable; config rollback; tenant isolation; replay idempotency.
- **Failure/DLQ:** dedup store down -> score all + note; config invalid -> reject + retain prior; PG down -> retry/DLQ; tenant mismatch -> reject + audit.

---

## 8. Failure Modes & Degraded Behavior

| Scenario | Behavior |
| :--- | :--- |
| Config unavailable | Use last-known-active; log warning; record version |
| Config invalid | Reject activation; retain prior active; audit |
| Dedup service failure | Skip dedup; score all evidence; note over-count; audit |
| RAG unavailable/timeout | Score deterministically; `enrichment_status` set; no blocking |
| PostgreSQL unavailable | Defer; retry; DLQ on permanent failure |
| Factor computation error | Default factors; flag for review; log |
| Tenant isolation violation | Reject at ingress; audit; no score |

---

## 9. Common Project Rules Compliance

- §2.1: Gold-only; `ocsf_event` immutable; outputs in pipeline context/risk records.
- §2.2: UTC timestamps; propagate `tenant_id`/`agent_id`/`device_id`/`event_id`/`trace_id`/`idempotency_key`.
- §2.3: downstream of detection/correlation; no reimplementation.
- §2.4: RAG optional/non-blocking; evidence-grounded.
- §2.5: deterministic; LLM never authoritative; confidence concepts distinct.
- §2.6: emits one `DetectionFinding`/`RiskAssessment` contract to Incident Builder; no incident logic.
- §2.7: broker-agnostic; at-least-once + idempotency + DLQ; PG SoR; tenant isolation; no secrets.

---

## 10. Design Decisions (ADR-0016)

| # | Decision | Chosen |
| :--- | :--- | :--- |
| D1 | Scoring mechanism | Deterministic Python + versioned JSON config |
| D2 | Factor format | `factors[{name, weight, value, reason}]` |
| D3 | Dedup scope | Per risk-assessment window (MVP) |
| D4 | Tenant isolation | `tenant_id` leading keys/indexes |
| D5 | Version governance | Versioned config + immutable audit |
| D6 | Confidence | Distinct metrics |
| D7 | Non-MITRE | Classification recorded, never a scoring input |

---

## 11. Open Items & Handoffs

1. **G4 (blocking):** `scoring-config` factor `source` must not treat `classification_category` as a score input; add approved source(s) for correlation multiplicity/privilege context or defer.
2. **Severity casing:** implement to `severityName` enum; document lowercase mapping.
3. **Defaults:** approved default weights and severity ranges required before RS-2.
4. **Handoff:** `RiskAssessment` -> `mdr.incidents.build`; incident builder owns grouping/lifecycle.

---

## 12. Deferred (Phase 2+)

- Dynamic re-scoring on config-version change; historical risk trends.
- Per-industry templates; factor weight auto-tuning.
- Cross-window evidence dedup; distributed dedup at scale.
- Multi-tenant MSP scoring overrides; RLS; Kafka/Event Hubs migration.
