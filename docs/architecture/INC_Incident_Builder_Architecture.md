# Incident Builder Architecture

Version: 1.1
Status: APPROVED - ALL PHASES
Gate 2 Approval: 2026-11-26
Scope: Phase 1 Windows MVP, with Phase 2+ multi-OS extensibility seams.
Gate 1 Reference: `docs/requirements/components/INC_Incident_Requirements.md`
  approved `APPROVED - ALL PHASES` on 2026-11-18.
Related: `docs/architecture/MDR_End_to_End_Architecture.md` (Section 9),
`docs/architecture/MIT_RET_AI_Enrichment_Architecture.md`,
`docs/requirements/components/RSK_Risk_Scoring_Requirements.md`,
`docs/adr/ADR-0007`, `docs/adr/ADR-0009`, `docs/adr/ADR-0012`.

## 1. Purpose and Audience

This document defines the architecture for the Incident Builder component of
the MDR platform. It covers incident creation from DetectionFinding contracts,
lifecycle management, severity determination, audit trails, assignment,
collaboration, false-positive handling, and query/search. It also defines the
non-blocking relationship with MITRE RAG enrichment output.

Audience: `@mdr-architect`, `@mdr-contract`, `@backend-engineer`,
`@frontend-engineer`, `@windows-endpoint-agent`, `@unit-test-engineer`,
`@integration-test-engineer`.

## 2. Scope and Phased Boundaries

### 2.1 Phase 1 (Windows MVP)

- Windows 10/11 endpoints only (per INC-001).
- Single-host deployment with PostgreSQL system of record and Redis ephemeral
  state.
- Incident Builder consumes a single `DetectionFinding` contract
  (`origin_type`: `single_pattern` | `correlated_sequence`).
- Deterministic risk scoring feeds incident severity; MITRE RAG enrichment is
  optional and non-blocking (enrichment_status propagated).
- Incident lifecycle statuses: `new` → `open` → `investigating` → `resolved`
  → `closed`.
- Tenant isolation enforced via `tenant_id` from verified JWT claims.
- Notification via Teams webhook and WebSocket push to analyst console.
- Automated non-MITRE classification is preserved on findings and incidents;
  analysts can retroactively attach confirmed MITRE techniques with an
  immutable audit entry (INC-009, MIT-007).

### 2.2 Phase 2+ (Future)

- Linux/macOS endpoints and on-prem/cloud servers via existing Silver contract.
- Multi-tenant/MSP administration: multiple tenants per incident, assignment
  rules, escalation policies.
- Advanced correlation: ordering, duplicate detection, clock-drift across
  regions; configurable `group_by_keys` per rule.
- Additional notification channels: Slack, email, pager duty, SMS.
- Full incident lifecycle with SLA tracking per status; auto-escalation.
- Severity mapping per-MSP override; AI-assisted severity suggestion
  (non-authoritative).

### 2.3 Seams Preserved

- `ocsf_event` strictly immutable; all incident outputs in `pipeline_context`.
- `tenant_id` isolation across DB, Redis, streams, RAG filters, and APIs.
- Broker-agnostic `EventBus`/`MessageBroker` abstraction for incident
  publication.
- Risk scoring remains deterministic; LLMs never compute authoritative score.
- RAG output flows into `pipeline_context.enrichment`, never mutating
  `ocsf_event`.
- Incident Builder never re-runs detection, correlation, RAG, or scoring.

## 3. Architectural Principles and Invariants

1. **Consolidation:** Incident Builder consumes one `DetectionFinding` contract
   whether triggered by a single Pattern Template or multi-event Correlation
   Template (common_project_rules §2.6).
2. **Immutability:** `ocsf_event` strictly immutable; incident findings,
   enrichment output, and audit records live in `pipeline_context` or durable
   audit logs.
3. **Deterministic severity:** Incident severity derived from configurable
   risk-score ranges; MITRE mapping confidence informs but never overrides
   (common_project_rules §2.5).
4. **Non-blocking enrichment:** RAG failure/timeout/unavailability never blocks
   incident creation; `enrichment_status` propagated to incident output
   (MIT-004, common_project_rules §2.4).
5. **Tenant isolation:** Strict `tenant_id` isolation everywhere including
   incident queries, assignments, and cross-tenant prevention
   (common_project_rules §2.7).
6. **Auditability:** All incident lifecycle changes recorded in immutable audit
   log with before/after hashes, operator attribution, and timestamps
   (INC-003).
7. **No destructive deletion:** Original evidence and findings preserved when
   incident is resolved or closed (INC-006 AC-6).
8. **Classification provenance:** Automated `rag_suggested_techniques[]` and
   non-MITRE `classification_category` are preserved unchanged; analyst
   `confirmed_mitre_techniques[]` are additive, separately audited, and never
   overwrite automated output or historical risk scores (INC-009).

## 4. Component Architecture

### 4.1 Component Boundaries

| Component | Owns | Must not own |
|---|---|---|
| Incident Builder | Consolidates DetectionFinding into Gold incident; lifecycle transitions; audit trail; enrichment_status propagation; classification provenance and retroactive MITRE attribution | Detection logic, correlation rules, RAG generation, risk score computation |
| Risk Scorer | Deterministic risk_score/severity computation; configurable ranges | Incident content authoring, LLM-based scoring |
| RAG Orchestrator | Optional downstream enrichment; confirmed_observations, interpretations, hypotheses, missing_evidence, knowledge_refs | Risk scoring authority, incident content |
| Notification Service | Teams delivery by severity/status; WS push to analyst console | Incident content authoring, lifecycle rules |
| Console API | Tenant-scoped REST + WS push + catch-up; incident query/search/export | Business/detection logic |
| Persistence (PostgreSQL) | Durable storage of incidents, findings, audit logs, severity mapping versions | Ephemeral correlation windows (Redis) |

### 4.2 Component Catalog

| Component | Phase 1 MVP | Phase 2+ target |
|---|---|---|
| Incident Builder | Python async, FastAPI/asyncio, single host | Horizontal scaled workers; MSP multi-tenant views |
| Risk Scorer | Python + versioned JSON configs | Same, scaled |
| RAG Orchestrator | Python async, provider-agnostic, non-blocking | Horizontal scaled workers |
| Notification Service | Python (Teams webhook/Graph API) | Slack/email/pager/SMS connectors |
| Console API | FastAPI REST + WebSocket push | Scaled behind gateway |
| System of Record | PostgreSQL (JSONB + typed indexes) | Managed HA PostgreSQL + read replicas |
| Ephemeral State | Redis (correlation windows, idempotency keys) | Redis Cluster / managed |
| Archive | Local or S3-compatible blob store | Cloud object storage |

## 5. End-to-End Data Flow

### 5.1 Incident Creation Flow (per DetectionFinding)

```
DetectionFinding
    │
    ├── Risk Scorer computes deterministic risk_score/severity (no RAG dependency)
    │
    ▼ (optional, non-blocking downstream)
RAG Orchestrator invoked:
    │   └── Output: enrichment_status, confirmed_observations,
    │       evidence_supported_interpretations, hypotheses, missing_evidence,
    │       knowledge_refs (ATT&CK techniques), model_metadata
    │
    ▼
Incident Builder:
    │   1. Accept DetectionFinding (origin_type: single_pattern \| correlated_sequence)
    │   2. Group correlated findings by group_by_keys (time window, event_type,
    │      class_uid, device_id); apply completion policy
    │   3. Generate incident title/summary from detection events (deterministic)
    │   4. Assign severity from risk_scorer (configurable risk-score ranges)
    │   5. Preserve classification_category/classification_reason and attach
    │      automated rag_suggested_techniques[] from RAG knowledge_refs (if available)
    │   6. Propagate enrichment_status ("completed"/"unavailable"/"degraded"/"timeout")
    │   7. Build timeline from event_time(s) across findings
    │   8. Persist Gold Incident → PostgreSQL (JSONB + typed indexes)
    │   9. Append immutable audit log entry (before/after hashes)
    │   10. Publish incident creation event to broker
    │   11. Notify: Teams message + WS push to analyst console
    │   12. Return incident_id
    │
    ▼
Incident output consumed by Console API, Notification Service, Analyst Console
```

### 5.2 Incident Lifecycle Flow

```
Incident Created (status=new)
    │
    ├── Authorized user updates status → open → investigating → resolved → closed
    │       → each transition recorded in audit log with user + timestamp
    │
    ├── Assignment/reassignment to user/team (JWT RBAC, tenant-scoped)
    │       → assignment change recorded in audit log
    │
    ├── Investigation notes/comments recorded with author + timestamp
    │
    ├── Resolution: record resolution details + closure reason
    │       → preserve incident info + findings; do not delete evidence
    │
    ├── False-positive marking: mark finding/incident as false positive
    │       → retain determination for detection-quality tuning
    │       → record rationale + responsible user
    │
    └── Reopen: resolved/closed incidents can be reopened
        → record reopened_by + reopened_at + new findings appended
```

### 5.3 Retroactive MITRE Attribution Flow

```
Incident (any status)
    │
    ├── Analyst reviews automated rag_suggested_techniques[] and the preserved
    │   classification_category / classification_reason
    │
    ├── Analyst attaches one or more confirmed techniques:
    │       - technique/sub-technique ID(s)
    │       - rationale
    │       - operator identity from verified JWT
    │
    ├── Append to confirmed_mitre_techniques[] (additive):
    │       - never overwrite rag_suggested_techniques[] or classification_category
    │       - never modify original findings, enrichment output or historical risk score
    │
    ├── Append immutable audit entry:
    │       action = retroactive_mitre_tag
    │       before_hash / after_hash, operator, timestamp, rationale
    │
    └── Threat reporting and confirmed ATT&CK coverage include confirmed
        techniques; original automated classification history is retained
```

## 6. Key Design Decisions and Alternatives

| Decision | Chosen | Alternative Considered | Trade-off |
|---|---|---|---|
| Input contract | Single `DetectionFinding` | Separate contracts per detection type | Simplifies API; unifies single-pattern and correlated detections; avoids reimplementing detection/correlation |
| `origin_type` | `single_pattern` \| `correlated_sequence` | Separate incident types | Enables both direct incident creation and multi-event correlation without separate code paths |
| `enrichment_status` propagation | Always included in incident output | Omit when unavailable | Ensures analysts see MITRE availability state; per MIT-004 non-blocking guarantee |
| Never re-run detection/RAG/scoring | Explicit contract rule | Re-run on incident update | Prevents duplicate work; incident is definitive snapshot of findings at creation time |
| Correlation completion policy | Time-window + event-count + duplicate + clock-drift | No completion policy; immediate incident | Consistent with CorrelationTemplate design; configurable per rule; avoids premature incidents |
| Severity mapping | Configurable risk-score ranges (JSON config) | Fixed ranges per component | Versioned, configurable per tenant/MSP; requires config management |
| False-positive vs duplicate | Distinct concepts with separate audit entries | Treated as same outcome | Clearer distinction supports detection-quality tuning; additional schema complexity |
| Audit logging | Append-only with before/after hashes | Mutable incident table | Immutable history for compliance; additional storage overhead |
| Retroactive MITRE attribution | Separate audited `confirmed_mitre_techniques[]`, additive only | Overwrite automated techniques | Preserves provenance and historical classification; adds audit storage (INC-009) |

## 7. Data Model

### 7.1 Incident Schema (PostgreSQL)

| Field | Type | Description |
|---|---|---|
| `incident_id` | UUID (PK) | Unique incident identifier |
| `tenant_id` | UUID (NOT NULL, indexed) | Owning tenant |
| `title` | TEXT | Incident summary from detection events |
| `summary` | TEXT | Detailed security context |
| `severity` | TEXT | `informational` \| `low` \| `medium` \| `high` \| `critical` |
| `risk_score` | INTEGER (0-100) | Deterministic score from Risk Scorer |
| `status` | TEXT | `new` \| `open` \| `investigating` \| `resolved` \| `closed` |
| `origin_type` | TEXT | `single_pattern` \| `correlated_sequence` |
| `findings` | JSONB | Array of DetectionFinding references with `finding_id`, `evidence_ref`, `risk_score`, `severity`, `enrichment_status`, `mitre_mapping_confidence` |
| `rag_suggested_techniques` | JSONB | Automated ATT&CK technique/sub-technique IDs from RAG `knowledge_refs` |
| `confirmed_mitre_techniques` | JSONB | Analyst-confirmed techniques; additive and never overwrites automated suggestions |
| `classification_category` | TEXT | `mitre_attack` or non-MITRE category (`policy_violation`/`health`/`operational`/`anomaly`) |
| `classification_reason` | TEXT | Deterministic reason for the assigned classification |
| `classification_history` | JSONB | Preserved automated classification history when an initially non-MITRE incident is later confirmed malicious |
| `enrichment_status` | TEXT | `completed` \| `unavailable` \| `degraded` \| `timeout` |
| `timeline` | JSONB | Array of `{event_time, event_type, source}` ordered by `event_time` |
| `severity_mapping_version` | VARCHAR | Version of severity mapping applied |
| `created_at_utc` | TIMESTAMP WITH TIME ZONE | Incident creation timestamp |
| `updated_at_utc` | TIMESTAMP WITH TIME ZONE | Last update timestamp |
| `created_by` | TEXT | JWT subject or system user |
| `updated_by` | TEXT | Last user who modified the incident |
| `false_positive` | BOOLEAN | Whether marked as false positive |
| `false_positive_rationale` | TEXT | Rationale for false-positive marking |

### 7.2 Audit Log Schema (PostgreSQL)

| Field | Type | Description |
|---|---|---|
| `audit_id` | UUID (PK) | Unique audit entry identifier |
| `incident_id` | UUID (FK) | Associated incident |
| `tenant_id` | UUID (NOT NULL, indexed) | Tenant scope |
| `trace_id` | UUID | Trace identifier for observability |
| `event_id` | UUID | Associated detection event |
| `operator` | TEXT | User or system that performed action |
| `action` | TEXT | `create` \| `update` \| `status_change` \| `false_positive_mark` \| `reopen` \| `retroactive_mitre_tag` |
| `before_hash` | TEXT | Hash of incident state before change |
| `after_hash` | TEXT | Hash of incident state after change |
| `details` | JSONB | Structured or free-form change details |
| `timestamp_utc` | TIMESTAMP WITH TIME ZONE | Audit entry timestamp |

### 7.3 Severity Mapping Schema

| Field | Type | Description |
|---|---|---|
| `mapping_id` | UUID (PK) | Unique mapping identifier |
| `tenant_id` | UUID (NOT NULL, indexed) | Tenant scope (NULL for global default) |
| `risk_score_min` | INTEGER | Lower bound of risk score range |
| `risk_score_max` | INTEGER | Upper bound of risk score range |
| `severity` | TEXT | `informational` \| `low` \| `medium` \| `high` \| `critical` |
| `mapping_version` | VARCHAR | Version of this mapping |
| `effective_from_utc` | TIMESTAMP WITH TIME ZONE | When this mapping became active |
| `effective_to_utc` | TIMESTAMP WITH TIME ZONE | When this mapping was superseded |
| `changed_by` | TEXT | User who last modified |

### 7.4 Indexes

- `CREATE INDEX idx_incidents_tenant_status ON incidents(tenant_id, status);`
- `CREATE INDEX idx_incidents_tenant_severity ON incidents(tenant_id, severity);`
- `CREATE INDEX idx_incidents_tenant_created ON incidents(tenant_id, created_at_utc);`
- `CREATE INDEX idx_incidents_tenant_risk ON incidents(tenant_id, risk_score);`
- `CREATE INDEX idx_audit_incident ON audit_log(incident_id, timestamp_utc);`
- `CREATE INDEX idx_audit_tenant ON audit_log(tenant_id, timestamp_utc);`

## 8. INC Requirement Coverage Matrix

| INC ID | Requirement | Satisfied By |
|---|---|---|
| INC-001 | Incident creation & grouping | Section 5.1: `origin_type`, `group_by_keys`, idempotency via `event_id` uniqueness; unique `incident_id`; traceability via `finding_id` → `event_id` |
| INC-002 | Incident information & context | Section 5.1: `summary`, `affected device/user` from `tenant_id`/`device_id`, `detection results` (findings list), `risk_score`/`severity`, `rag_suggested_techniques` from RAG, `timeline` |
| INC-003 | History & audit trail | Section 7.2: append-only audit log with `before_hash`/`after_hash`, operator, action, timestamp; status history; evidence references |
| INC-004 | Lifecycle management | Section 5.2: status transitions `new`→`open`→`investigating`→`resolved`→`closed`; authorized updates via JWT RBAC; investigation notes/resolution preserved |
| INC-005 | Assignment & collaboration | Section 4: assignment/reassignment with JWT RBAC; notes/comments with author+timestamp; assignment changes in audit log; tenant-restricted |
| INC-006 | Investigation outcome & FP handling | Section 5.2: resolution/closure reason; false-positive marking with rationale; reopen support; evidence preservation |
| INC-007 | Query & search | Console API: filter by status/severity/risk_score/device/user/time_range; tenant-scoped via JWT; role-restricted; export authorized |
| INC-008 | Severity determination | Section 7.3: configurable risk-score ranges; versioned mapping recorded with incident; severity changes in audit log separate from risk_score |
| INC-009 | Retroactive MITRE attribution | Section 5.3: separate `confirmed_mitre_techniques[]` vs `rag_suggested_techniques[]`; additive attachments with operator, timestamp, rationale; immutable audit entry; original classification and findings preserved |

## 9. Failure Modes and Fallback

| Failure Scenario | Incident Builder Behavior | INC Impact |
|---|---|---|
| RAG unavailable/timeout | Incident created; `enrichment_status` = "unavailable"/"timeout"; `rag_suggested_techniques` empty | MIT-004: incident creation never blocked |
| `mitre_mapping_confidence` = 0 | Risk score computed without MITRE context; severity unchanged | INC-008: severity from configurable ranges only |
| Correlation window timeout | Incident created with partial findings; `completion` status noted | INC-001: grouping still occurs; duplicates avoided via `event_id` |
| Tenant isolation violation | Incident rejected at ingress; audit log entry | INC-001 AC-2: tenant association enforced |
| PostgreSQL unavailable | Incident creation deferred; event re-queued to broker with retry | At-least-once delivery; DLQ on permanent failure |
| Risk Scorer unavailable | Incident cannot be created (deterministic risk required) | Blocker: detection pipeline must resolve scoring before incident creation |

## 10. Gate 3 Contract Authoring Targets (`@mdr-contract`)

The following **Phase 1 schemas** must be defined before `/contract` implementation:

1. **DetectionFinding extension** — `origin_type`, `evidence_refs`, `detection_confidence`, `mitre_mapping_confidence`, `enrichment_status`, `risk_score`, `severity`, `factors[{name, weight, value, reason}]`, `trace_id`, `event_id`, `tenant_id`
2. **Incident output schema** — `incident_id`, `title`, `summary`, `severity`, `status`, `origin_type`, `findings[{...}]`, `rag_suggested_techniques[{...}]`, `confirmed_mitre_techniques[{...}]`, `classification_category`, `classification_reason`, `classification_history`, `enrichment_status`, `timeline[{...}]`, `created_at_utc`, `updated_at_utc`, `created_by`, `tenant_id`
3. **Incident notification frame** — WS push format: `incident_id`, `title`, `severity`, `status`, `enrichment_status`, `timestamp`; catch-up API response format
4. **Consolidation policy schema** — `group_by_keys`, `completion_policy` (time_window, max_events, timeout, duplicate_threshold, clock_drift_tolerance)
5. **Audit log incident schema** — `incident_id`, `trace_id`, `event_id`, `operator`, `action`, `before_hash`/`after_hash`, `timestamp_utc`, `details`
6. **False-positive marking schema** — `false_positive`: `marked_by`, `marked_at_utc`, `rationale`; `reopen_data`: `previously_closed_by`, `previously_closed_at_utc`
7. **Severity mapping schema** — `risk_score` ranges → `severity`; `mapping_version`; `mapping_changed_at_utc`; `changed_by`
8. **Incident query & search contract** — query params: `status`, `severity`, `risk_score_min/max`, `device_id`, `user`, `time_range`, `page`, `per_page`
9. **Retroactive MITRE attribution schema** — `rag_suggested_techniques[]`, `confirmed_mitre_techniques[]`, `classification_category`, `classification_reason`, `attached_by`, `attached_at_utc`, `rationale`, `audit_entry_id`

## 11. Open Items

- **INC-001 ambiguity:** Exact `origin_type` discrimination criteria between `single_pattern` and `correlated_sequence`.
- **INC-001 ambiguity:** Default correlation completion policy values (time_window, max_events, timeout, duplicate_threshold).
- **INC-008 ambiguity:** Default risk-score ranges for severity mapping before user configures.
- **INC-002 ambiguity:** How RAG `confirmed_observations` vs `evidence_supported_interpretations` maps to incident `summary`/`supporting_evidence`.
- **INC-006 ambiguity:** Specific conditions that trigger reopening a resolved/closed incident.
- **INC-007 ambiguity:** Export format (CSV vs JSON) and fields included.

## 12. Gate 2 Status

This architecture is `APPROVED - ALL PHASES` with Gate 2 Approval recorded on
2026-11-26. Gate 2 is locked; `/contract` (Gate 3) is now unlocked.
