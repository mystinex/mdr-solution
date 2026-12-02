# MDR Event Detection Implementation Plan (Phase 1 MVP)

Status: APPROVED GATES - READY FOR IMPLEMENTATION (MVP)
Owner: `@backend-engineer`
Scope: Phase 1 Windows MVP (Gold -> DetectionFinding), with Phase 2+ seams preserved.
Gates: Gate 1 (DET/COR/NRM/RSK/INC), Gate 2 (`docs/architecture/MDR_Detection_Architecture.md`,
`docs/architecture/MDR_Correlation_Architecture.md`, `docs/adr/ADR-0022-*.md`),
Gate 3 (`contracts/pipeline/**`, `contracts/gold/**`) are APPROVED.

Related:
- `docs/architecture/MDR_Detection_Architecture.md`
- `docs/architecture/MDR_Correlation_Architecture.md`
- `docs/architecture/MDR_Normalization_Architecture.md`
- `docs/uc/DET-010_UC-01_scenario_catalog.md` .. `DET-010_UC-06_scenario_catalog.md`
- `contracts/pipeline/**`, `contracts/gold/gold-envelope.schema.json`
- `common_project_rules.md` §2.1-§2.7, §2.3-§2.6

This plan converts the approved detection architecture and contracts into an ordered,
contract-driven delivery sequence. It implements **Phase 1 MVP only**; Phase 2+
items are listed in Section G and must not be built now.

---

## A. Prerequisites & Environment

Checklist that must be satisfied before task B1 starts:

- [ ] PostgreSQL reachable; migration `db/migrations/0001_init.sql` applied
      (detection findings, quarantine, enrichment, correlation-related tables).
- [ ] Redis reachable with Streams enabled and AOF persistence on
      (consumer group `cg.detection`, TTL correlation state) per ADR-0007 and
      ADR-0022.
- [ ] Detection content store initialized: versioned Event/Pattern/Correlation
      templates and maps, loadable through `contracts/api/detection-content-*.schema.json`.
- [ ] Secrets/config via environment or secret manager; no hardcoded values.
- [ ] Observability baseline: structlog JSON logs, OpenTelemetry trace propagation,
      Prometheus metrics endpoint.
- [ ] Canonical contracts available under `contracts/` (Gate 3 locked); no schema
      re-derivation in code.

---

## B. Dependency-Ordered Task Breakdown

Tasks are ordered so each consumes only already-built upstream behavior. Each task
must pass local lint/type-check/build before handoff.

| ID | Task | Depends on |
| :-- | :--- | :--- |
| B1 | Gold envelope consumer: validate and admit `ocsf_event` + `pipeline_context`; reject non-Gold payloads | A |
| B2 | Detection content loader + validator for Event/Pattern/Correlation templates and maps (versioned, activation/rollback) | B1 |
| B3 | Event Template classifier: match `ocsf_class_uid`, `activity_ids`, required fields, tags; support mapped OCSF and explicitly identified unmapped events | B2 |
| B4 | Pattern Map routing (`event_template_id` -> `pattern_template_id[]`) | B3 |
| B5 | Pattern Template evaluator: stateless predicates against `ocsf_event`; emit direct detection, correlation signal, or both; operator registry | B4 |
| B6 | Correlation Map routing (`pattern_id` -> `correlation_template_id[]`) | B5 |
| B7 | Correlation Template engine: `group_by_keys`, `window_seconds`, `sequence`/`threshold`, `required_patterns`, out-of-order/clock-drift tolerance, completion policy | B6, Redis state |
| B8 | `DetectionFinding` emission: `origin_type` (`single_pattern`/`correlated_sequence`), evidence refs, `detection_confidence`, rule stage/id/version | B5, B7 |
| B9 | Idempotency: Redis + DB backstop; key includes `rule_version` | B8 |
| B10 | Retry/DLQ + PostgreSQL quarantine records for detection failures | B9 |
| B11 | Postgres persistence of completed findings/correlations | B8 |
| B12 | Non-blocking MITRE RAG hook: `try/catch` at pipeline boundary; propagate `enrichment_status`; never block | B8 |
| B13 | Risk / Incident handoff: emit finding only; do not populate `risk_assessment`; Incident Builder consumes finding | B11, B12 |
| B14 | Golden + integration test suite (see Section E) | B1-B13 |

Parallelizable once B2 is done: B3-B5 (pattern path) and B6-B7 (correlation path)
can proceed concurrently by separate engineers; B8 gates both.

---

## C. Contract -> Module Map

Every task consumes canonical contracts by repo-relative path. No task may
hand-edit or re-derive these schemas.

| Task | Input contract(s) | Output contract(s) |
| :--- | :--- | :--- |
| B1 | `contracts/gold/gold-envelope.schema.json` | admitted Gold envelope (in-memory) |
| B2 | `contracts/pipeline/event-template.schema.json`, `contracts/pipeline/pattern-map.schema.json`, `contracts/pipeline/pattern-template.schema.json`, `contracts/pipeline/correlation-map.schema.json`, `contracts/pipeline/correlation-template.schema.json`, `contracts/pipeline/config/detection-content-config.schema.json`, `contracts/api/detection-content-validate-response.schema.json` | validated content set |
| B3 | `contracts/pipeline/event-template.schema.json` (`event-template.unmapped.valid-full.json` fixture) | event classification result |
| B4 | `contracts/pipeline/pattern-map.schema.json` | routed pattern template ids |
| B5 | `contracts/pipeline/pattern-template.schema.json`, `contracts/pipeline/correlation-signal.schema.json` | pattern match / correlation signal |
| B6 | `contracts/pipeline/correlation-map.schema.json` | routed correlation template ids |
| B7 | `contracts/pipeline/correlation-template.schema.json`, `contracts/pipeline/correlation-window-state.schema.json` | completed correlation |
| B8 | `contracts/pipeline/detection-finding.schema.json` | `DetectionFinding` |
| B9 | `contracts/pipeline/detection-finding.schema.json` (idempotency_key/trace fields) | deduplicated finding |
| B10 | `contracts/pipeline/dlq-envelope.schema.json`, `contracts/pipeline/quarantine-record.schema.json`, `contracts/messaging/messaging-envelope.schema.json` | DLQ / quarantine records |
| B11 | `contracts/pipeline/detection-finding.schema.json` | persisted finding rows |
| B12 | `contracts/pipeline/rag/rag-output-envelope.schema.json` (downstream boundary only) | `enrichment_status` on finding |
| B13 | `contracts/pipeline/detection-finding.schema.json`, `contracts/pipeline/risk/risk-assessment.schema.json` (must remain unpopulated by detection), `contracts/pipeline/incident.schema.json` (downstream) | handoff |
| B14 | `contracts/fixtures/golden/**`, `contracts/fixtures/pipeline/**` | test artifacts |

---

## D. Acceptance Traceability & Definition of Done

Each task's DoD cites at least one requirement ID + acceptance criterion and its
contracts. Cross-check against `docs/requirements/MDR_Requirement_Traceability_Matrix.md`.

| Task | Requirement IDs | Acceptance criteria (AC) | Contracts |
| :--- | :--- | :--- | :--- |
| B1 | NRM-001, NRM-004 | Gold wrapper immutable `ocsf_event`; unmapped marker + provenance refs | `gold-envelope` |
| B2 | DET-007..DET-009, COR-005 | Versioned validated config; activation/rollback audited | `event-template`, `pattern-*`, `correlation-*`, `detection-content-config` |
| B3 | DET-001, NRM-004 AC8 | Mapped + explicitly identified unmapped classification; no routing logic | `event-template` |
| B4 | DET-009 | Pattern Map is routing only; no detection logic | `pattern-map` |
| B5 | DET-002..DET-006, SEC-006 | Stateless predicates; direct detection and/or signal; operator registry | `pattern-template`, `correlation-signal` |
| B6 | COR-005 | Correlation Map is routing only | `correlation-map` |
| B7 | COR-005, COR-006, REL-005 | Group/window/mode/order/clock-drift; configurable completion | `correlation-template`, `correlation-window-state` |
| B8 | DET-010, DET-011 | Unified `DetectionFinding` for both origin types; confidence separated from risk | `detection-finding` |
| B9 | REL-004, REL-007 | Idempotent emit; key includes `rule_version`; no duplicates | `detection-finding` |
| B10 | REL-005 | Failed detection to DLQ/quarantine without dropping evidence | `dlq-envelope`, `quarantine-record` |
| B11 | REL-005, ADR-0009 | Findings persisted to system of record | `detection-finding` |
| B12 | MIT-004 | RAG failure/timeout never blocks detection/scoring/incident; `enrichment_status` set | `rag-output-envelope` |
| B13 | RSK-004, INC-001 | Detection never populates risk assessment; single finding contract to Incident Builder | `risk-assessment`, `incident` |
| B14 | DET-010, OBS-004 | Golden UC-01..06 pass; cross-tenant isolation; degraded modes verified | fixtures |

DoD standard for every task: builds + lint + type-check clean; consumes only the
listed contracts; logs structured JSON with `tenant_id`/`trace_id`/`event_id`;
does not mutate `ocsf_event`.

---

## E. Test Strategy

### E.1 Golden fixtures (Silver -> Gold -> DetectionFinding)
- Directory: `contracts/fixtures/golden/<uc-id>/` with `silver.json`,
  `gold.json`, `detection-finding.json`.
- One triplet per DET-010 scenario: UC-01..UC-06 (Section G of this plan lists
  the mapping table to finalize).
- Include mapped (OCSF) and explicitly identified unmapped (e.g. Defender)
  examples.
- Validate every fixture against its schema in CI (`silver-envelope`,
  `gold-envelope`, `detection-finding`) so fixtures cannot drift from contracts.

### E.2 Unit tests
- Event Template classification including unmapped opt-in.
- Pattern predicates per operator; direct-detection and signal-only paths.
- Correlation sequence/threshold, out-of-order and clock-drift tolerance,
  completion policy.
- Idempotency: repeated delivery yields one finding; DB backstop after Redis loss.

### E.3 Integration tests
- End-to-end Silver -> Gold -> pattern/correlation -> `DetectionFinding` for each
  UC-01..06.
- RAG unavailable/timeout -> incident still produced with `enrichment_status`.
- Correlation state store unavailable -> degrade to explicit observation, no drop.
- Cross-tenant isolation: no cross-tenant finding/config leakage.

### E.4 Failure / DLQ tests
- Force stage failure -> DLQ envelope + quarantine record; replay idempotent.

---

## F. Risks & Degraded-Mode Behaviors

| Scenario | Required behavior | Task / test |
| :--- | :--- | :--- |
| Content cache/store unavailable | Detection continues using last-known-good config; surface degraded state | B2, B14 |
| RAG unavailable/timeout | Emit finding; `enrichment_status` = `unavailable`/`timeout`; no blocking | B12, E.3 |
| Correlation state store (Redis) unavailable | Degrade to explicit observation; never drop events | B7, E.3 |
| Config invalid/partial activation | Reject activation; retain prior active version; audit | B2, B14 |
| Duplicate/replayed message | Idempotent emit via Redis + DB backstop | B9, E.2 |

Key risks: clock drift handling correctness (B7), operator-registry expression
safety (B5, SEC-006), and contract drift between detection output and downstream
risk/incident consumers (B13).

---

## G. Deferred (Phase 2+ — do NOT implement in MVP)

- Optional audited re-detection job over retained Gold events.
- Kafka/Event Hubs broker migration (ADR-0007 thresholds).
- Dedicated vector store for RAG (ADR-0006 migration path).
- Multi-OS collectors and additional OCSF classes.
- Row-level security (RLS) tenant isolation (ADR-0011 future).

### DET-010 scenario -> fixture mapping (to finalize in B14)
| Fixture id | Scenario catalog |
| :--- | :--- |
| uc-01 | `docs/uc/DET-010_UC-01_scenario_catalog.md` |
| uc-02 | `docs/uc/DET-010_UC-02_scenario_catalog.md` |
| uc-03 | `docs/uc/DET-010_UC-03_scenario_catalog.md` |
| uc-04 | `docs/uc/DET-010_UC-04_scenario_catalog.md` |
| uc-05 | `docs/uc/DET-010_UC-05_scenario_catalog.md` |
| uc-06 | `docs/uc/DET-010_UC-06_scenario_catalog.md` |
