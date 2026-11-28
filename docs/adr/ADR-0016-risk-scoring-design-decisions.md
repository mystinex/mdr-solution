# ADR-0016: Risk Scoring Design Decisions

Status: APPROVED - ALL PHASES
Date: 2026-11-19
Gate 2 Approval: 2026-11-26
Related Requirements: RSK-001, RSK-002, RSK-003, RSK-004, RSK-005,
  RSK-006
Related Architecture: `docs/architecture/RSK_Risk_Scoring_Architecture.md`,
`docs/architecture/MDR_End_to_End_Architecture.md`,
`docs/architecture/INC_Incident_Builder_Architecture.md`,
`docs/architecture/MIT_RET_AI_Enrichment_Architecture.md`

## Context

The Risk Scorer component must evaluate the security significance of detected
and correlated activities and assign a risk score to help prioritize potential
threats. Multiple architectural choices are needed for scoring mechanism,
factor format, deduplication scope, tenant isolation, version governance, and
confidence separation.

## Options Considered

### Decision 1: Scoring mechanism

1. **LLM-based scoring.** LLM evaluates detection evidence and computes risk
   score. Simple integration but non-deterministic; LLMs can hallucinate; risk
   score varies for identical inputs; cannot be audited or reproduced reliably.
   Violates common_project_rules §2.5 ("Never use an LLM as the authoritative
   risk calculator").
2. **Deterministic Python + versioned JSON configs.** Risk score computed from
   deterministic rules; same inputs + same config = identical score; fully
   auditable; versioned configs enable rollback and traceability.

**Decision:** Option 2 — Deterministic Python + versioned JSON configurations.
Guarantees determinism and auditability per RSK-001 AC-5 and RSK-005 AC-2.

### Decision 2: Factor format

1. **Open-text explanations.** LLM-generated narrative explaining risk score.
   Flexible but non-deterministic; cannot be compared or queried consistently.
2. **Structured factors `factors[{name, weight, value, reason}]`.** Each factor
   has a name, numeric weight, extracted value, and human-readable reason;
   enables consistent querying, comparison, and explanation.

**Decision:** Option 2 — Structured factors with name, weight, value, and
reason per RSK-001 and RSK-003.

### Decision 3: Deduplication scope

1. **Per-risk-assessment window.** Duplicate evidence tracked within a single
   risk assessment cycle (e.g., per DetectionFinding processing).
2. **Across correlation windows.** Duplicate evidence tracked across multiple
   risk assessment windows; more complex state management.

**Decision:** Option 2 — Per-risk-assessment window for MVP. Same evidence not
counted more than once within a single risk assessment per RSK-002 AC-2.
Cross-window dedup deferred to Phase 2+.

### Decision 4: Tenant config isolation

1. **Query-level filtering only.** Adds `tenant_id` to WHERE clauses but relies
   on developer discipline; risk of cross-tenant config leakage.
2. **`tenant_id` leading composite keys and indexes.** Every table indexed with
   `tenant_id` as leading column; APIs derive `tenant_id` from verified JWT
   claims and reject mismatches.

**Decision:** Option 2 — Application-level isolation with `tenant_id` leading
composite keys and indexes per common_project_rules §2.7 and RSK-005 AC-3.

### Decision 5: Version governance

1. **Ad-hoc versioning.** Config changes without formal version tracking;
   rollback difficult; no audit trail of what changed when.
2. **Versioned config + immutable audit trail.** Each config version tracked;
   changes validated before activation; previous versions retained; audit log
   records before/after hashes.

**Decision:** Option 2 — Versioned configuration with immutable audit trail per
RSK-005 AC-1 through AC-5.

### Decision 6: Confidence separation

1. **Combined confidence score.** Single confidence metric combining detection,
   MITRE mapping, and risk score into one value. Simpler but loses nuance;
   cannot distinguish between low detection confidence and high risk score.
2. **Distinct metrics.** `detection_confidence`, `mitre_mapping_confidence`,
   and `risk_score`/`severity` reported separately; risk score never substituted
   for confidence values.

**Decision:** Option 2 — Distinct, separately reported metrics per RSK-004
AC-1 and common_project_rules §2.5.

## Decision

Adopt all six decisions above as the Risk Scoring architecture.

Key rules:
- Deterministic Python scoring with versioned JSON configs; no LLM as
  authoritative risk calculator.
- Structured factors `factors[{name, weight, value, reason}]`.
- Evidence dedup within single risk assessment window for MVP.
- `tenant_id` leading composite keys and indexes for tenant isolation.
- Versioned configs with immutable audit trail; changes validated before
  activation.
- `detection_confidence`, `mitre_mapping_confidence`, and `risk_score`/`severity`
  kept as distinct metrics; risk score never substitutes for confidence.
- Non-MITRE classification is recorded with the score for traceability but does
  not by itself change any scoring input (RSK-006).

## Trade-offs

- Deterministic scoring is less flexible than LLM-based scoring but guarantees
  reproducibility and auditability.
- Structured factors enable consistent querying but lack narrative richness;
  enhanced explanation formats deferred to Phase 2+.
- Per-assessment dedup may miss cross-window duplications; acceptable for MVP;
  cross-window dedup in Phase 2+.
- Application-level tenant isolation depends on developer discipline;
  mitigated by shared repository helpers and cross-tenant integration tests.
- Version governance adds storage for audit history but guarantees rollback
  capability.

## Security and Failure Impact

- Risk scoring never uses LLMs as authoritative calculator; no AI hypothesis
  injection into risk scores (RSK-004 AC-4).
- Tenant-specific scoring overrides do not affect other tenants (RSK-005 AC-3).
- All scoring configuration changes recorded in immutable audit log with
  before/after hashes (RSK-005 AC-5).
- Invalid configs rejected at activation; previous valid version retained.
- Risk scoring failures are recoverable via retry; DLQ on permanent failure.
- `tenant_id` isolation enforced on all scoring queries; mismatches rejected.

## Migration Path

- Phase 2+: Multi-tenant scoring overrides per MSP/customer.
- Phase 2+: Dynamic re-scoring when scoring configuration version changes.
- Phase 2+: Historical risk score trend analysis; per-industry scoring
  templates.
- Phase 2+: Configurable factor weight auto-tuning based on detection quality
  metrics.
