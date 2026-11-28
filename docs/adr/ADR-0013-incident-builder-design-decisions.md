# ADR-0013: Incident Builder Design Decisions

Status: APPROVED - ALL PHASES
Date: 2026-11-19
Gate 2 Approval: 2026-11-26
Related Requirements: INC-001, INC-002, INC-003, INC-004, INC-005, INC-006,
  INC-007, INC-008, INC-009
Related Architecture: `docs/architecture/INC_Incident_Builder_Architecture.md`,
`docs/architecture/MDR_End_to_End_Architecture.md`,
`docs/architecture/MIT_RET_AI_Enrichment_Architecture.md`

## Context

The Incident Builder must consolidate detection findings into actionable
incidents while preserving the immutability of `ocsf_event`, maintaining
deterministic risk scoring, ensuring non-blocking MITRE RAG enrichment, and
enforcing strict tenant isolation. Multiple architectural choices are needed
for incident creation, lifecycle management, severity determination, audit
trails, and false-positive handling.

## Options Considered

### Decision 1: Incident input contract

1. **Separate contracts per detection type** (`single_pattern_finding`,
   `correlated_sequence_finding`). Adds schema complexity and requires the
   builder to handle two distinct entry points; risks duplicating logic.
2. **Single `DetectionFinding` contract with `origin_type` field.** Unifies
   single-pattern and correlated detections into one entry point; the builder
   never re-runs detection, correlation, RAG, or scoring. Simplifies the API
   and implementation.

**Decision:** Option 2 — Single `DetectionFinding` contract with
`origin_type: single_pattern | correlated_sequence`.

### Decision 2: Enrichment status propagation

1. **Omit enrichment output when RAG unavailable.** Incident output incomplete;
   analysts cannot distinguish "MITRE not consulted" from "MITRE not
   applicable."
2. **Always propagate `enrichment_status`** (`completed`/`unavailable`/
   `degraded`/`timeout`) on the incident output, even when RAG fails.
   Incident creation never blocks.

**Decision:** Option 2 — Always propagate `enrichment_status`. Per MIT-004 and
common_project_rules §2.4, enrichment is optional and non-blocking; incident
creation must proceed regardless of RAG availability.

### Decision 3: Never re-run detection/correlation/RAG/scoring

1. **Re-run pipelines on every incident update.** Guarantees fresh data but
   duplicates work, risks inconsistent results, and violates the principle that
   an incident is a snapshot of findings at creation time.
2. **Never re-run; incident is a definitive snapshot.** Findings, enrichment,
   and risk scores are captured at creation and never recalculated by the
   builder.

**Decision:** Option 2 — Never re-run detection, correlation, RAG, or scoring
during incident lifecycle updates. (common_project_rules §2.6)

### Decision 4: Correlation completion policy

1. **No completion policy; create incident immediately on first pattern match.**
   Fastest time-to-incident but risks premature/duplicate incidents for
   multi-event sequences that never complete.
2. **Completion policy with time-window, max-events, timeout,
   duplicate_threshold, clock_drift_tolerance.** Delays incident finalization
   until sequence is complete or window expires; avoids premature duplicates.

**Decision:** Option 2 — Apply a completion policy for
`origin_type: correlated_sequence`. Correlated incidents are created with
partial findings if the window times out; duplicates are avoided via `event_id`
uniqueness and idempotency keys.

### Decision 5: Severity determination

1. **Fixed severity ranges per component.** Simple but not configurable per
   tenant/MSP; cannot evolve without code changes.
2. **Configurable risk-score ranges (JSON config, versioned).** Severity
   derived from risk score ranges; each incident records
   `severity_mapping_version`; severity changes recorded separately from
   `risk_score` in audit log.

**Decision:** Option 2 — Configurable severity mapping via versioned JSON
config ranges. (INC-008)

### Decision 6: False-positive vs duplicate distinction

1. **Treat both as "not an incident" with no separate audit trail.** Loses
   signal for detection-quality tuning; cannot distinguish FP from duplicate.
2. **Distinct concepts with separate audit entries.** False-positive marking
   records rationale and retains evidence for tuning; duplicates prevented at
   creation via idempotency.

**Decision:** Option 2 — Distinct false-positive marking (with rationale,
retained for detection-quality tuning) from duplicate prevention (at creation
via `event_id` uniqueness). (INC-006)

### Decision 7: Audit logging

1. **Mutable incident table (overwrite on update).** Simple but loses history
   of status changes, severity changes, and analyst actions; not audit-ready.
2. **Append-only audit log with before/after hashes.** Every lifecycle change
   (create, update, status_change, false_positive_mark, reopen) recorded with
   operator, timestamp, and immutable hash pair; history available for review.

**Decision:** Option 2 — Append-only audit log with before/after hashes.
(INC-003, common_project_rules §2.7)

### Decision 8: Incident lifecycle statuses

1. **Open-ended free-text status.** Flexible but no enforced transitions;
   hard to query and report on consistently.
2. **Fixed status enum:** `new` → `open` → `investigating` → `resolved` →
   `closed`. Enforced transitions; each change audited with user + timestamp.

**Decision:** Option 2 — Fixed status lifecycle with enforced transitions.
(INC-004)

### Decision 9: Tenant isolation

1. **PostgreSQL row-level security (RLS) from day one.** Strong database-level
   enforcement but adds policy authoring, connection-role management, and
   migration complexity during MVP iteration.
2. **Application-level enforcement with `tenant_id` leading composite
   keys/indexes.** Simple to build and test; tenant scoping in every query and
   repository.

**Decision:** Option 2 for the MVP — Application-level isolation with
`tenant_id` leading composite keys and indexes, plus mandatory tenant scoping
in repositories, API claim validation, and Redis key namespaces. RLS planned
for Phase 2+ as defense-in-depth. (common_project_rules §2.7, ADR-0011)

### Decision 10: Retroactive MITRE attribution

1. **Let analysts overwrite automated techniques.** Loses provenance and
   historical context; not auditable and risks tampering.
2. **Separate, audited analyst-confirmed list.** Incidents expose
   `confirmed_mitre_techniques[]` (analyst-confirmed) distinct from automated
   `rag_suggested_techniques[]`; each attachment appends an immutable audit
   entry (user, timestamp, rationale); original detection, enrichment and
   historical risk score remain unchanged.

**Decision:** Option 2 — Separate audited analyst-confirmed attribution with
append-only audit entries; automated suggestions and historical findings are
preserved. (INC-009, common_project_rules §2.6)

## Decision

Adopt all ten decisions above as the Incident Builder architecture.

Key rules:
- Single `DetectionFinding` contract with `origin_type` field; no re-running
  of detection/correlation/RAG/scoring.
- `enrichment_status` always propagated (`completed`/`unavailable`/
  `degraded`/`timeout`); incident creation never blocked by RAG failure.
- Correlation completion policy applied for `correlated_sequence` incidents;
  duplicates avoided via `event_id` uniqueness.
- Severity derived from configurable, versioned risk-score ranges; severity
  changes audited separately from risk score.
- False-positive marking distinct from duplicate prevention; evidence
  preserved on close/resolve.
- Append-only audit log with before/after hashes for all lifecycle changes.
- Fixed lifecycle statuses: `new` → `open` → `investigating` → `resolved` →
  `closed`.
- Application-level `tenant_id` isolation with leading composite keys.

## Trade-offs

- Single contract requires clear `origin_type` discrimination criteria
  (open item: exact rules for `single_pattern` vs `correlated_sequence`).
- Completion policy delays correlated incident finalization but avoids
  premature duplicates.
- Configurable severity ranges require config management before use.
- Application-level tenant isolation depends on developer discipline; mitigated
  by shared repository helpers and cross-tenant integration tests.
- Append-only audit log adds storage overhead but guarantees auditability.

## Security and Failure Impact

- Cross-tenant access attempts are rejected and audited via `tenant_id`
  isolation.
- RAG failure never blocks incident creation; `enrichment_status` surfaces the
  state to analysts.
- Immutable audit log with before/after hashes guarantees non-repudiation.
- Original evidence and findings preserved when incidents are closed/resolved;
  no destructive deletion.

## Migration Path

- Phase 2+: Add PostgreSQL RLS on tenant-scoped tables as defense-in-depth
  without changing repository contracts.
- Phase 2+: MSP multi-tenant incident views with per-tenant severity mapping
  overrides and auto-escalation.
- Phase 2+: Additional notification channels (Slack, email, pager, SMS)
  behind the same broker abstraction.
