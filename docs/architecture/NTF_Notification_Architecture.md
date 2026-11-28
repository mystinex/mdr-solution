# Notification Architecture

Version: 1.0
Status: APPROVED - ALL PHASES
Gate 2 Approval: 2026-11-19
Scope: Phase 1 Windows MVP, with Phase 2+ multi-channel extensibility seams.
Gate 1 Reference: `docs/requirements/components/NTF_Notification_Requirements.md`
  approved `APPROVED - ALL PHASES` on 2026-11-18.
Related: `docs/architecture/MDR_End_to_End_Architecture.md`,
`docs/architecture/INC_Incident_Builder_Architecture.md`,
`docs/adr/ADR-0007`, `docs/adr/ADR-0009`, `docs/adr/ADR-0015`.

## 1. Purpose and Audience

This document defines the architecture for the Notification component of
the MDR platform. It covers notification creation, delivery, status tracking,
preferences, channel configuration, throttling, deduplication, audit trails,
and the non-blocking relationship with incident creation.

Audience: `@mdr-architect`, `@mdr-contract`, `@backend-engineer`,
`@frontend-engineer`, `@unit-test-engineer`, `@integration-test-engineer`.

## 2. Scope and Phased Boundaries

### 2.1 Phase 1 (Windows MVP)

- Microsoft Teams notifications only (per NTF-001).
- Single-host deployment with PostgreSQL system of record and Redis
  ephemeral state.
- Notification payload includes incident summary, severity, risk score,
  incident reference, affected device/user, MITRE technique.
- Notification delivery is non-blocking: failures never block incident
  creation, updates, or console availability (NTF-004 AC-4, NTF-005 AC-4).
- Delivery status tracking with success/failure association to incident
  and channel (NTF-004).
- Tenant-scoped notification preferences by severity, channel, and recipient
  (NTF-003).
- Channel and recipient configuration with credential protection
  (NTF-006).
- Delivery throttling: max 60 notifications/recipient/channel/hour,
  configurable within approved bounds (NTF-005 AC-3).
- Deduplication: no more than one notification per incident event,
  channel, recipient within any 15-minute window (NTF-005 AC-2).

### 2.2 Phase 2+ (Future)

- Email notifications (NTF-002), Slack notifications (NTF-F01),
  additional channels.
- Per-incident channel selection via preferences; multiple channels per
  incident.
- MSP administration: multiple tenants per notification; channel ownership
  per tenant; MSP admin API.
- Advanced throttling: per-recipient, per-channel, per-priority queues;
  dynamic rate limiting based on SLA.
- Delivery analytics: heatmaps, time-to-deliver metrics, per-channel
  success rates; export to BI tools.
- Per-channel templates; LLM-aided summary generation (non-authoritative);
  multilingual support.

### 2.3 Seams Preserved

- `tenant_id` isolation across DB queries, API responses, WS subscription,
  channel configurations, and delivery status.
- Non-blocking delivery: notification failures never block incident
  creation or processing.
- Immutable audit log with before/after hashes for all configuration
  changes and delivery attempts.
- Console API catch-up contract for missed notifications.
- WebSocket real-time push for notification status updates.

## 3. Architectural Principles and Invariants

1. **Non-blocking delivery:** Notification failures never block incident
   creation, updates, or console availability (NTF-005 AC-4,
   common_project_rules §2.4).
2. **Tenant isolation:** `tenant_id` enforced on every query, API response,
   channel configuration, and delivery status (NTF-006,
   common_project_rules §2.7).
3. **Deduplication:** Max one notification per incident event, channel,
   recipient within 15-minute window (NTF-005 AC-2).
4. **Delivery status visibility:** Successful and unsuccessful deliveries
   tracked and associated with incident and channel (NTF-004).
5. **Configurable preferences:** Severity-based filtering, channel
   enable/disable, recipient management (NTF-003).
6. **Credential protection:** Channel credentials and endpoints never
   exposed in logs or to unauthorized users (NTF-006 AC-2).
7. **Volume throttling:** Max configurable notifications per recipient and
   channel per hour (NTF-005 AC-3).
8. **Auditability:** All configuration changes, delivery attempts, and
   status updates recorded in immutable audit log (NTF-004, NTF-005,
   NTF-006 AC-5).

## 4. Component Architecture

### 4.1 Component Boundaries

| Component | Owns | Must not own |
|---|---|---|
| Notification Service | Delivers Teams notifications; non-blocking try/catch; retry with exponential backoff; deduplication | Incident content authoring, channel credential storage |
| Delivery Status Service | Tracks per-channel delivery status; associates with incident_id and channel; records failures and successes | Notification content generation |
| Preferences Service | Tenant-scoped notification preferences: severity filtering, channel enable/disable, recipient management | Incident severity determination |
| Channel Configuration Service | Secure channel/recipient configuration within tenant scope; credential protection; audit trail on changes | Incident lifecycle rules |
| Volume Throttling Service | Max notifications per recipient/channel/hour; per-hour counters; graceful degradation | Notification content generation |
| Console API | Tenant-scoped REST + catch-up contract; notification status queries; export authorized results | Business/detection logic |
| Persistence | Durable storage of notifications, delivery status, preferences, channel configs, audit logs | Ephemeral correlation windows (Redis) |

### 4.2 Component Catalog

| Component | Phase 1 MVP | Phase 2+ target |
|---|---|---|
| Notification Service | Python async, Teams webhook/Graph API | Slack/email/pager/SMS connectors; horizontal workers |
| Delivery Status Service | Python async, PostgreSQL JSONB | Scaled consumers; dedicated status store |
| Preferences Service | Python async, PostgreSQL | Scaled; MSP preference overrides |
| Channel Configuration Service | Python async, PostgreSQL, secret manager for credentials | Per-channel templates; LLM-aided summaries |
| Volume Throttling Service | Python async, Redis counters | Dynamic rate limiting based on SLA |
| Console API | FastAPI REST + WebSocket push | Scaled behind gateway |
| System of Record | PostgreSQL (JSONB + typed indexes) | Managed HA PostgreSQL + read replicas |
| Archive | Local or S3-compatible blob store | Cloud object storage |

## 5. End-to-End Data Flow

### 5.1 Notification Delivery Flow (per Incident Creation)

```
Incident Created (status=new)
    │
    ├── Notification Service triggered (non-blocking, try/catch)
    │   ├── Check tenant-scoped preferences (severity filter, channel enable/disable)
    │   ├── Check volume throttle (max 60/recipient/channel/hour)
    │   ├── Check deduplication (15-min window per incident event + channel + recipient)
    │   ├── If all checks pass → send Teams webhook notification
    │   │   ├── Payload: incident_id, title, severity, risk_score, status,
    │   │   │   affected_device, affected_user, mitre_technique, risk_score,
    │   │   │   detection_summary, tenant_id, trace_id, event_id
    │   │   └── On success → delivery status = "delivered"
    │   │   └── On failure → retry 3x with exponential backoff + jitter
    │   │       ├── 1st retry: 1s + jitter
    │   │       ├── 2nd retry: 5s + jitter
    │   │       ├── 3rd retry: 30s + jitter
    │   │       └── Permanent failure → delivery status = "failed"
    │   ├── Delivery Status Service records status
    │   │   ├── incident_id, channel, recipient, status, timestamp_utc
    │   │   └── before_hash/after_hash in audit log
    │   └── WS push to analyst console (real-time status update)
    │
    └── Incident creation continues (never blocked by notification failure)
```

### 5.2 Notification Preferences Flow

```
Authorized user updates preferences (JWT RBAC: tenant_admin, analyst_write)
    │
    ├── Channel Configuration Service validates request
    │   ├── tenant_id from verified JWT claims; reject mismatches
    │   ├── Credential_ref stored in secret manager (never raw)
    │   ├── Test notification trigger supported
    │   └── Changes recorded in audit trail with author + timestamp
    │
    ├── Preferences Service applies changes
    │   ├── Severity-based filtering
    │   ├── Channel enable/disable
    │   ├── Recipient management within tenant scope
    │   └── updated_by + updated_at_utc recorded
    │
    └── Console API returns updated preferences; WS push optional
```

## 6. Key Design Decisions and Alternatives

| Decision | Chosen | Alternative Considered | Trade-off |
|---|---|---|---|
| Channel priority | Teams only for MVP | Email + Slack from day one | Meets NTF-001 MVP requirement; avoids premature multi-channel complexity |
| Non-blocking delivery | try/catch at service boundary; incident creation proceeds | Block pipeline on notification failure | Per common_project_rules §2.4; NTF-005 AC-4 compliance |
| Retry strategy | Exponential backoff + jitter; max 3 retries (configurable) | Fixed interval; unlimited retries | Balances reliability without overwhelming channels; NTF-005 AC-3 |
| Deduplication | 15-minute window per incident event + channel + recipient | No dedup; send every time | Prevents notification storms; slight delay for rapid repeated events |
| Tenant isolation | `tenant_id` on all DB queries/API/WS; JWT derivation | Query-level filtering only | Prevents cross-tenant leakage; requires disciplined implementation |
| Audit trail | Append-only log with before/after hashes | Mutable table overwrite | Compliance-ready history; additional storage overhead |
| Volume throttling | Max 60 notifications/recipient/channel/hour (configurable) | Unlimited; no throttle | Prevents recipient exhaustion; configurable within approved bounds |
| Credential storage | Secret manager reference (never raw in logs) | Plaintext credential storage | Security compliance; adds secret manager dependency |

## 7. Data Model

### 7.1 Notification Schema (PostgreSQL)

| Field | Type | Description |
|---|---|---|
| `notification_id` | UUID (PK) | Unique notification identifier |
| `incident_id` | UUID (NOT NULL, indexed) | Associated incident |
| `tenant_id` | UUID (NOT NULL, indexed) | Owning tenant |
| `channel_type` | TEXT | `teams` (MVP), email/slack (Phase 2+) |
| `title` | TEXT | Incident summary |
| `severity` | TEXT | `informational` \| `low` \| `medium` \| `high` \| `critical` |
| `risk_score` | INTEGER (0-100) | Incident risk score |
| `payload` | JSONB | Full notification payload (JSON-safe, no secrets) |
| `status` | TEXT | `pending` \| `delivered` \| `failed` |
| `attempt` | INTEGER | Current attempt number |
| `error_code` | TEXT | Delivery error code (if failed) |
| `error_message` | TEXT | Delivery error message (if failed) |
| `sent_at_utc` | TIMESTAMP WITH TIME ZONE | First send timestamp |
| `delivered_at_utc` | TIMESTAMP WITH TIME ZONE | Successful delivery timestamp |
| `created_at_utc` | TIMESTAMP WITH TIME ZONE | Notification creation timestamp |

### 7.2 Delivery Status Schema

| Field | Type | Description |
|---|---|---|
| `status_id` | UUID (PK) | Unique delivery status identifier |
| `incident_id` | UUID (NOT NULL, indexed) | Associated incident |
| `channel` | TEXT | Delivery channel (`teams`, `email`, `slack`) |
| `recipient` | TEXT | Notification recipient address |
| `status` | TEXT | `pending` \| `delivered` \| `failed` |
| `attempt` | INTEGER | Attempt number |
| `error_code` | TEXT | Error code if failed |
| `error_message` | TEXT | Error message if failed |
| `attempted_at_utc` | TIMESTAMP WITH TIME ZONE | Attempt timestamp |
| `delivered_at_utc` | TIMESTAMP WITH TIME ZONE | Successful delivery timestamp |
| `tenant_id` | UUID (NOT NULL, indexed) | Tenant scope |

### 7.3 Preferences Schema

| Field | Type | Description |
|---|---|---|
| `preference_id` | UUID (PK) | Unique preference set identifier |
| `tenant_id` | UUID (NOT NULL, indexed) | Owning tenant |
| `severity_filters` | JSONB | `{informational: enable/disable, low: enable/disable, ...}` |
| `channel_filters` | JSONB | `{teams: enable/disable, email: enable/disable, ...}` |
| `recipients` | JSONB | `[{recipient_id, address, role, enabled, created_by, created_at_utc}]` |
| `updated_by` | TEXT | User who last modified |
| `updated_at_utc` | TIMESTAMP WITH TIME ZONE | Last modification timestamp |

### 7.4 Channel Configuration Schema

| Field | Type | Description |
|---|---|---|
| `channel_id` | UUID (PK) | Unique channel configuration identifier |
| `tenant_id` | UUID (NOT NULL, indexed) | Owning tenant |
| `channel_type` | TEXT | `teams` (MVP), email/slack (Phase 2+) |
| `credential_ref` | TEXT | Protected reference to secret manager (never raw) |
| `recipients` | JSONB | `[{recipient_id, address}]` |
| `is_default` | BOOLEAN | Whether this is the default channel |
| `is_enabled` | BOOLEAN | Whether channel is active |
| `created_by` | TEXT | User who created |
| `created_at_utc` | TIMESTAMP WITH TIME ZONE | Creation timestamp |
| `updated_by` | TEXT | User who last modified |
| `updated_at_utc` | TIMESTAMP WITH TIME ZONE | Last modification timestamp |

### 7.5 Indexes

- `CREATE INDEX idx_notifications_tenant_incident ON notifications(tenant_id, incident_id);`
- `CREATE INDEX idx_notifications_tenant_status ON notifications(tenant_id, status);`
- `CREATE INDEX idx_notifications_tenant_created ON notifications(tenant_id, created_at_utc);`
- `CREATE INDEX idx_delivery_status_incident ON delivery_status(incident_id, channel, recipient);`
- `CREATE INDEX idx_delivery_status_tenant ON delivery_status(tenant_id, attempted_at_utc);`
- `CREATE INDEX idx_preferences_tenant ON preferences(tenant_id);`
- `CREATE INDEX idx_channel_config_tenant ON channel_config(tenant_id, channel_type);`
- `CREATE INDEX idx_audit_notification ON audit_log(incident_id, timestamp_utc);`

## 8. NTF Requirement Coverage Matrix

| NTF ID | Requirement | Satisfied By |
|---|---|---|
| NTF-001 | Messaging Platform Notifications (Teams) | Section 5.1: Teams webhook delivery; payload includes summary, severity, risk score, incident reference; authorized recipients via tenant isolation |
| NTF-003 | Notification Preferences | Section 7.3: severity_filters, channel_filters, recipients; tenant-scoped; authorized user management |
| NTF-004 | Notification Status | Section 7.2: delivery status tracking; success/failure association with incident and channel; audit log |
| NTF-005 | Notification Delivery Reliability | Section 5.1: retry with backoff; dedup within 15-min window; volume throttle 60/hr; failures don't block incident creation |
| NTF-006 | Channel Configuration & Recipient Authorization | Section 7.4: tenant-scoped channels; credential_ref protection; JWT RBAC; test notification; audit trail on changes |
| NTF-002 | Email Notifications (Future) | Section 2.2: Phase 2+ channel extensibility |
| NTF-F01 | Slack Notifications (Future) | Section 2.2: Phase 2+ channel extensibility |

## 9. Failure Modes and Fallback

| Failure Scenario | Notification Service Behavior | NTF Impact |
|---|---|---|
| Teams webhook 4xx/5xx | Retry 3x with exponential backoff + jitter; on permanent failure → status = "failed"; audit log entry | NTF-004: delivery status visible; NTF-005: incident creation unaffected |
| Retry exhaustion | status = "failed"; no further retries | Operator can review via audit log; incident creation unaffected |
| 15-min dedup window | Skip duplicate notification; only first delivered | NTF-005 AC-2 compliance |
| Tenant isolation violation | Reject at ingress; audit log entry; error to operator | Security violation; no cross-tenant notification |
| Preferences service unavailable | Default to sending all notifications; surface degraded status | NTF-003: preferences optionally disabled; incident creation unaffected |
| Volume limit exceeded | Throttle notifications; record "rate_limited" status; continue at reduced rate | NTF-005 AC-3: failures don't block incident creation |
| Secret manager unavailable | Channel configuration changes blocked; existing credentials cached briefly | NTF-006 AC-2: credential protection maintained |

## 10. Gate 3 Contract Authoring Targets (`@mdr-contract`)

The following **Phase 1 schemas** must be defined before `/contract` implementation:

1. **Notification output schema** — `notification_id`, `incident_id`, `title`, `severity`, `risk_score`, `channel`, `payload`, `status`, `attempt`, `error_code`, `error_message`, `sent_at_utc`, `delivered_at_utc`, `created_at_utc`, `tenant_id`, `trace_id`
2. **Delivery status schema** — `status_id`, `incident_id`, `channel`, `recipient`, `status`, `attempt`, `error_code`, `error_message`, `attempted_at_utc`, `delivered_at_utc`, `tenant_id`
3. **Preferences schema** — `preference_id`, `tenant_id`, `severity_filters`, `channel_filters`, `recipients[{recipient_id, address, role, enabled}]`, `updated_by`, `updated_at_utc`
4. **Channel configuration schema** — `channel_id`, `tenant_id`, `channel_type`, `credential_ref`, `recipients[{recipient_id, address}]`, `is_default`, `is_enabled`, `created_by`, `created_at_utc`, `updated_by`, `updated_at_utc`
5. **Volume throttle schema** — `throttle_id`, `tenant_id`, `channel_type`, `recipient`, `max_per_hour`, `current_per_hour`, `reset_at_utc`, `updated_by`, `updated_at_utc`
6. **Audit log notification schema** — `audit_id`, `incident_id`, `trace_id`, `event_id`, `operator`, `action`, `before_hash`/`after_hash`, `timestamp_utc`, `details`
7. **Teams webhook payload schema** — JSON-safe format with incident details; no secrets
8. **Catch-up API contract** — `GET /notifications?incident_id=...&catch-up=true`; tenant-scoped via JWT `tenant_id`; role-restricted

## 11. Open Items

- **NTF-005 ambiguity:** Exact retry policy values (max retries, backoff intervals, jitter formula).
- **NTF-005 ambiguity:** Volume throttle default — is 60/hr configurable from setup or fixed?
- **NTF-001 ambiguity:** Teams webhook vs Graph API — which delivery mechanism for MVP?
- **NTF-003 ambiguity:** Preference inheritance — do tenant-level preferences override global defaults?
- **NTF-004 ambiguity:** Audit retention period for notification delivery logs?
- **NTF-006 ambiguity:** Cross-tenant MSP notification visibility — all tenants or assigned only?
- **NTF-002/NTF-F01 ambiguity:** Email/Slack template design — fixed format vs LLM-generated summaries?

## 12. Gate 2 Status

This architecture is `APPROVED - ALL PHASES` with Gate 2 Approval recorded on
2026-11-19. Gate 2 is locked; `/contract` (Gate 3) is now unlocked.
