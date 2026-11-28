# Risk Scoring Architecture

Version: 1.1
Status: APPROVED - ALL PHASES
Gate 2 Approval: 2026-11-26
Scope: Phase 1 Windows MVP, with Phase 2+ multi-tenant configuration seams.
Gate 1 Reference: `docs/requirements/components/RSK_Risk_Scoring_Requirements.md`
  approved `APPROVED - ALL PHASES` on 2026-11-18.
Related: `docs/architecture/MDR_End_to_End_Architecture.md`,
`docs/architecture/INC_Incident_Builder_Architecture.md`,
`docs/architecture/MIT_RET_AI_Enrichment_Architecture.md`,
`docs/adr/ADR-0016`.

## 1. Purpose and Audience

This document defines the architecture for the Risk Scorer component of the MDR
platform. It covers deterministic risk score calculation, evidence
deduplication, scoring explanation, confidence separation, scoring configuration
governance, and auditability. Risk scoring runs downstream of detection and
correlation, consumes `DetectionFinding` contracts, and never uses an LLM as the
authoritative risk calculator.

Audience: `@mdr-architect`, `@mdr-contract`, `@backend-engineer`,
`@frontend-engineer`, `@windows-endpoint-agent`, `@unit-test-engineer`,
`@integration-test-engineer`.

## 2. Scope and Phased Boundaries

### 2.1 Phase 1 (Windows MVP)

- Deterministic Python-based scoring driven by versioned JSON configuration.
- Risk score range 0 to 100; severity derived from configurable risk-score
  ranges (informational/low/medium/high/critical).
- Evidence deduplication within a risk assessment window: same evidence not
  counted more than once per assessment.
- Confidence separation: `detection_confidence`, `mitre_mapping_confidence`,
  and `risk_score`/`severity` are distinct, separately reported metrics.
- LLM never computes authoritative risk score or severity; unsupported AI
  hypotheses never increase any confidence value.
- Scoring configuration versioned, validated, deterministic, and auditable.
- Tenant isolation: `tenant_id` on all scoring config queries and risk score
  calculations; tenant-specific overrides do not affect other tenants.
- Audit trail: append-only log with before/after hashes for all configuration
  changes.

### 2.2 Phase 2+ (Future)

- Multi-tenant scoring overrides per MSP/customer.
- Dynamic re-scoring when scoring configuration version changes.
- Historical risk score trend analysis.
- Per-industry scoring templates.
- Configurable factor weight auto-tuning based on detection quality metrics.

### 2.3 Seams Preserved

- `ocsf_event` strictly immutable; risk scoring outputs live in
  `pipeline_context` or incident-level fields only.
- Risk scoring is downstream of detection/correlation; never re-runs
  detection, correlation, RAG, or incident building.
- `tenant_id` isolation enforced everywhere including scoring configs.
- Confidence concepts kept distinct; never conflated or substituted.

## 3. Architectural Principles and Invariants

1. **Deterministic scoring:** Same inputs + same scoring configuration =
   identical risk score. Versioned config ensures reproducibility (RSK-001 AC-5,
   RSK-005 AC-2).
2. **Configuration-driven:** Risk score, severity, contributing factors, and
   evidence references are all derived from scoring configuration, not hardcoded
   (RSK-001 AC-3, RSK-005 AC-1).
3. **LLM prohibition:** LLMs never compute authoritative risk score or
   severity; unsupported AI hypotheses never increase detection confidence,
   mapping confidence, or risk score (RSK-004 AC-4, common_project_rules §2.5).
4. **Confidence separation:** `detection_confidence`,
   `mitre_mapping_confidence`, and `risk_score`/`severity` are distinct,
   separately reported metrics (RSK-004 AC-1).
5. **Explainability:** Every risk score has a structured explanation with
   contributing factors, supporting evidence, and traceability (RSK-003).
6. **Evidence deduplication:** Same evidence not counted more than once within
   a risk assessment; distinct activities not incorrectly treated as duplicates
   (RSK-002).
7. **Tenant isolation:** `tenant_id` enforced on all scoring config queries,
   evidence dedup queries, and risk score calculation inputs
   (RSK-005 AC-3, common_project_rules §2.7).
8. **Auditability:** All scoring configuration changes recorded in immutable
   audit log; each risk score records the config version used
   (RSK-005 AC-5, common_project_rules §2.7).
9. **Non-MITRE neutrality:** The presence or absence of a MITRE mapping does
   not by itself raise or lower a score; non-MITRE findings are scored
   deterministically from detection evidence. The classification category is
   recorded for traceability only (RSK-006).

## 4. Component Architecture

### 4.1 Component Boundaries

| Component | Owns | Must not own |
|---|---|---|
| Risk Scorer | Deterministic risk_score/severity computation; factor generation; confidence separation | LLM-based scoring; incident content authoring; detection logic |
| Scoring Config Repository | Versioned JSON config storage; validation before activation; tenant-scoped configs | Runtime detection rules; incident lifecycle |
| Evidence Deduplication Service | Duplicate evidence identification within risk assessment window; evidence ref preservation | Detection logic; correlation windows |
| Factor Generator | Production of `factors[{name, weight, value, reason}]` from detection events, MITRE techniques, event patterns | Incident severity override |
| Explanation Service | Assembly of factor explanations with supporting evidence and ATT&CK refs | LLM-based narrative generation |
| Audit Logger | Append-only log with before/after hashes for all configuration changes | Incident state transitions |

### 4.2 Component Catalog

| Component | Phase 1 MVP | Phase 2+ target |
|---|---|---|
| Risk Scorer | Python 3.12 async module, single host | Horizontal scaled workers |
| Scoring Config Repository | PostgreSQL JSONB | Managed HA PostgreSQL + read replicas |
| Evidence Deduplication Service | Python async module | Distributed dedup with Redis + PostgreSQL |
| Factor Generator | Python async module | Same, scaled |
| Explanation Service | Python async module | Same, with MITRE-enhanced narratives |
| Audit Logger | PostgreSQL append-only | Immutable cold archival (S3) |

## 5. End-to-End Data Flow

### 5.1 Risk Score Calculation Flow (per DetectionFinding)

```
DetectionFinding
    │
    ├── Risk Scorer receives DetectionFinding
    │   ├── Load active scoring config for tenant_id (versioned)
    │   ├── Extract detection events, MITRE techniques, event patterns
    │   ├── Run evidence deduplication within assessment window
    │   ├── Compute factors[{name, weight, value, reason}]
    │   ├── Aggregate weighted factors into risk_score (0-100)
    │   ├── Map risk_score to severity via configurable ranges
    │   ├── Attach detection_confidence and mitre_mapping_confidence (distinct)
    │   ├── Record config_version used
    │   ├── Record classification_category and classification_reason for
    │   │   traceability only; never use the category as a scoring input
    │   ├── Emit risk_score output
    │
    └── DetectionFinding enriched with risk_score/severity/confidence metrics
        │
        ▼ (optional, non-blocking downstream)
RAG Orchestrator → enrichment_status propagated (never overrides risk_score)
    │
    ▼
Incident Builder → consumes scored finding; never re-runs scoring
```

### 5.2 Scoring Configuration Lifecycle Flow

```
Config Creation/Update (tenant-scoped)
    │
    ├── Config validation before activation
    │   ├── Schema validation
    │   ├── Weight sum validation
    │   ├── Factor reference validation
    │   └── Tenant isolation validation
    │
    ├── Config version assigned (e.g., "v1.2.3")
    ├── Config set to active; previous version retained for traceability
    ├── Audit log entry: before_hash/after_hash, operator, timestamp
    ├── Risk scores from this point use new config version
    └── Historical incidents retain original config version for traceability
```

## 6. Key Design Decisions and Alternatives

| Decision | Chosen | Alternative Considered | Trade-off |
|---|---|---|---|
| **Scoring mechanism** | Deterministic Python + versioned JSON configs | LLM-based scoring | Guarantees determinism and auditability (RSK-001 AC-5, RSK-005); less flexible but satisfies no-LLM-authoritative rule |
| **Factor format** | `factors[{name, weight, value, reason}]` | Open-text explanations | Structured factors enable consistent querying and comparison; less narrative |
| **Deduplication scope** | Within single risk assessment window | Across correlation windows | Simpler MVP logic; may miss cross-window duplications (Phase 2+) |
| **Tenant config isolation** | `tenant_id` leading in config keys/indexes | Query-level filtering only | Stronger isolation; requires disciplined schema design |
| **Version governance** | Config version + immutable audit trail | Ad-hoc versioning | Predictable rollback; additional storage for audit history |
| **Confidence separation** | Explicit distinct metrics in all outputs | Combined confidence score | Clearer analyst understanding; more fields to maintain |
| **Non-MITRE scoring** | Classification recorded, never a scoring input | Boost/reduce score by MITRE presence | Keeps scoring deterministic and neutral; classification remains available for coverage/reporting (RSK-006) |

## 7. Data Model

### 7.1 Risk Score Output Schema

| Field | Type | Description |
|---|---|---|
| `risk_score` | INTEGER (0-100) | Overall risk score |
| `severity` | TEXT | `informational`/`low`/`medium`/`high`/`critical` |
| `detection_confidence` | FLOAT (0.0-1.0) | From detection pipeline; never substituted for risk score |
| `mitre_mapping_confidence` | FLOAT (0.0-1.0) | From MITRE RAG/mapping; never substituted for risk score |
| `classification_category` | TEXT | `mitre_attack` or non-MITRE category; recorded for traceability, never a scoring input |
| `classification_reason` | TEXT | Deterministic reason for the assigned classification |
| `factors` | [{`name`, `weight`, `value`, `reason`}] | Contributing factors with weights |
| `trace_id` | UUID | Observability trace identifier |
| `event_id` | UUID | Associated detection event |
| `tenant_id` | UUID | Owning tenant |
| `config_version` | VARCHAR | Scoring configuration version used |
| `calculated_at_utc` | TIMESTAMP WITH TIME ZONE | Calculation timestamp |

### 7.2 Scoring Config Schema

| Field | Type | Description |
|---|---|---|
| `config_id` | UUID (PK) | Unique config identifier |
| `config_version` | VARCHAR | Version string (e.g., "v1.2.3") |
| `is_active` | BOOLEAN | Whether currently active |
| `config` | JSONB | Scoring rules, weights, severity ranges, factor mappings |
| `description` | TEXT | Human-readable description |
| `tenant_id` | UUID (NOT NULL, indexed) | Owning tenant; NULL for global default |
| `changed_by` | TEXT | User who last modified |
| `changed_at_utc` | TIMESTAMP WITH TIME ZONE | Last modification |
| `created_at_utc` | TIMESTAMP WITH TIME ZONE | Creation timestamp |

### 7.3 Evidence Deduplication Schema

| Field | Type | Description |
|---|---|---|
| `dedup_id` | UUID (PK) | Unique dedup entry |
| `event_id` | UUID | Associated detection event |
| `evidence_ref` | TEXT | Reference to evidence (e.g., `DET-008:AGT-004`) |
| `tenant_id` | UUID (NOT NULL, indexed) | Tenant scope |
| `assessment_window_start` | TIMESTAMP WITH TIME ZONE | Risk assessment window start |
| `assessment_window_end` | TIMESTAMP WITH TIME ZONE | Risk assessment window end |
| `times_counted` | INTEGER | How many times this evidence appeared in assessments |
| `first_seen_utc` | TIMESTAMP WITH TIME ZONE | When first encountered |
| `last_seen_utc` | TIMESTAMP WITH TIME ZONE | When last encountered |

### 7.4 Explanation Schema

| Field | Type | Description |
|---|---|---|
| `factor_id` | UUID (PK) | Unique factor explanation identifier |
| `text` | TEXT | Human-readable factor explanation |
| `supporting_evidence` | JSONB | Evidence references supporting this factor |
| `attck_ref` | TEXT | MITRE ATT&CK technique ID if applicable |
| `confidence` | FLOAT (0.0-1.0) | Confidence in this factor's contribution |
| `trace_id` | UUID | Traceability to detection event |
| `event_id` | UUID | Associated detection event |
| `tenant_id` | UUID | Owning tenant |

### 7.5 Indexes

- `CREATE INDEX idx_risk_scores_tenant_event ON risk_scores(tenant_id, event_id);`
- `CREATE INDEX idx_risk_scores_tenant_score ON risk_scores(tenant_id, risk_score);`
- `CREATE INDEX idx_risk_scores_tenant_created ON risk_scores(tenant_id, calculated_at_utc);`
- `CREATE INDEX idx_scoring_config_tenant_active ON scoring_configs(tenant_id, is_active);`
- `CREATE INDEX idx_scoring_config_version ON scoring_configs(tenant_id, config_version);`
- `CREATE INDEX idx_evidence_dedup_tenant_event ON evidence_dedup(tenant_id, event_id);`
- `CREATE INDEX idx_evidence_dedup_window ON evidence_dedup(tenant_id, assessment_window_start, assessment_window_end);`

## 8. RSK Requirement Coverage Matrix

| RSK ID | Requirement | Satisfied By |
|---|---|---|
| RSK-001 | Risk Score Calculation | Section 5.1: risk_score 0-100, detection events + correlated activities, configurable scoring criteria, consistent for equivalent inputs/config, available for incident prioritization |
| RSK-002 | Evidence Deduplication | Section 7.3: dedup entry per evidence_ref; same evidence not counted more than once within assessment window; distinct activities not incorrectly treated as duplicates; traceability via event_id + evidence_ref |
| RSK-003 | Risk Score Explanation | Section 7.4: factor_id with text, supporting_evidence, attck_ref, confidence; traceability between scoring factors, supporting evidence, and calculated score |
| RSK-004 | Confidence Separation | Section 7.1: detection_confidence, mitre_mapping_confidence, risk_score/severity as separate fields; LLM never increases confidence; users can distinguish concepts via distinct output fields |
| RSK-005 | Scoring Configuration Governance | Section 7.2: config_version recorded with each score; equivalent inputs + config = same score; config validated before activation; previous versions retained; changes audited; tenant-specific overrides isolated |
| RSK-006 | Non-MITRE Finding Scoring | Section 3 (principle 9) + 5.1: classification recorded but never a scoring input; non-MITRE findings scored deterministically from detection evidence; MITRE factors bounded/configurable; unsupported hypotheses excluded |

## 9. Failure Modes and Fallback

| Failure Scenario | Risk Scorer Behavior | RSK Impact |
|---|---|---|
| Scoring config unavailable | Use last-known-active config; log warning | Risk score computed with default/previous config; config version recorded |
| Evidence dedup service failure | Skip dedup; score computed with all evidence; log warning | RSK-002 AC-2: potential over-counting noted in factors; audit log entry |
| Scoring config validation fails | Config not activated; previous version retained | No risk score computed with invalid config; audit log records rejection |
| PostgreSQL unavailable | Risk scoring deferred; DetectionFinding re-queued with retry | At-least-once delivery; DLQ on permanent failure |
| Factor computation error | Score computed with default factors; log error | Partial risk score; factors flagged for review |
| Tenant isolation violation | Request rejected at ingress; audit log entry | Security violation; no risk score computed |

## 10. Gate 3 Contract Authoring Targets (`@mdr-contract`)

The following **Phase 1 schemas** must be defined before `/contract` implementation:

1. **Risk score output schema** — `risk_score`, `severity`, `detection_confidence`, `mitre_mapping_confidence`, `classification_category`, `classification_reason`, `factors[{name, weight, value, reason}]`, `trace_id`, `event_id`, `tenant_id`, `config_version`, `calculated_at_utc`
2. **Scoring config schema** — `config_id`, `config_version`, `is_active`, `config` (JSONB with scoring rules), `tenant_id`, `changed_by`, `changed_at_utc`, `created_at_utc`
3. **Evidence dedup schema** — `dedup_id`, `event_id`, `evidence_ref`, `tenant_id`, `assessment_window`, `times_counted`, `first_seen_utc`, `last_seen_utc`
4. **Explanation schema** — `factor_id`, `text`, `supporting_evidence`, `attck_ref`, `confidence`, `trace_id`, `event_id`, `tenant_id`
5. **Config version transition schema** — `old_config_version`, `new_config_version`, `transition_status` (`pending`/`active`/`deprecated`), `transitioned_at_utc`, `audit_entry_id`
6. **Confidence separation schema** — Explicit distinction between `detection_confidence`, `mitre_mapping_confidence`, and `risk_score` in all outputs and APIs
7. **Tenant isolation filter schema** — `tenant_id` enforcement on all scoring config queries, evidence dedup queries, and risk score calculation inputs
8. **DetectionFinding extension** — Add `risk_score`, `severity`, `detection_confidence`, `mitre_mapping_confidence` fields

## 11. Open Items

| # | Ambiguity | RSK Requirement Impact |
|---|---|---|
| 1 | **Exact dedup window**: Per-detection? Per-incident? Per-timebox? What defines "within a risk assessment"? | RSK-002 AC-2: same evidence not counted more than once within a risk assessment |
| 2 | **Factor weight derivation**: How are `weight` values determined, validated, and updated? | RSK-001 AC-3: configurable scoring criteria; RSK-005 AC-3: validation before activation |
| 3 | **Severity mapping ranges**: Exact risk-score ranges for `informational`/`low`/`medium`/`high`/`critical`? | RSK-001: score 0-100; RSK-003: severity associated with factors |
| 4 | **Tenant override permission**: Are tenant-specific scoring overrides permitted in MVP? | RSK-005 AC-3: "where permitted" — need explicit permission decision |
| 5 | **AI hypothesis exclusion**: How is "unsupported AI hypothesis" defined and prevented? | RSK-004 AC-4: unsupported AI hypotheses shall not increase confidence/score |
| 6 | **Cross-tenant config sharing**: Can global/default configs be shared across tenants? | RSK-005: tenant-specific overrides isolated; sharing mechanism not defined |

## 12. Gate 2 Status

This architecture is `APPROVED - ALL PHASES` with Gate 2 Approval recorded on
2026-11-26. Gate 2 is locked; `/contract` (Gate 3) is now unlocked.
