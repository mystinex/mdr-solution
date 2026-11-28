# ADR-0015: Notification Design Decisions

Status: APPROVED - ALL PHASES
Date: 2026-11-19
Gate 2 Approval: 2026-11-19
Related Requirements: NTF-001, NTF-002, NTF-003, NTF-004, NTF-005, NTF-006, NTF-F01
Related Architecture: `docs/architecture/NTF_Notification_Architecture.md`,
`docs/architecture/MDR_End_to_End_Architecture.md`,
`docs/architecture/INC_Incident_Builder_Architecture.md`,
`docs/adr/ADR-0007`, `docs/adr/ADR-0009`

## Context

The Notification component must deliver security alerts and incident updates
to designated recipients through supported communication channels while
remaining non-blocking, tenant-isolated, reliable, and auditable. Multiple
architectural choices are needed for channel priority, delivery reliability,
deduplication, throttling, tenant isolation, credential protection, and audit
trails.

## Options Considered

### Decision 1: Channel priority

1. **Multiple channels (Teams + Email + Slack) from day one.** Adds
   infrastructure complexity for a 100-endpoint MVP before validating
   notification patterns.
2. **Microsoft Teams only for MVP.** Simpler integration with existing
   Microsoft ecosystem; meets NTF-001 MVP requirement; additional channels
   added in Phase 2+ behind channel abstraction.

**Decision:** Option 2 — Microsoft Teams only for MVP; Email (NTF-002) and
Slack (NTF-F01) planned for Phase 2+ behind a channel abstraction interface.

### Decision 2: Delivery failure handling

1. **Block incident creation on notification failure.** Guarantees
   notification delivery but violates the non-blocking principle; incidents
   cannot be created if Teams is down.
2. **Non-blocking delivery (try/catch at service boundary).** Incident
   creation proceeds regardless of notification outcome; delivery status
   tracked independently; operators review failures via audit log.

**Decision:** Option 2 — Non-blocking delivery. Notification failures never
block incident creation, updates, or console availability (NTF-004 AC-4,
NTF-005 AC-4, common_project_rules §2.4).

### Decision 3: Retry strategy

1. **Fixed interval retries.** Simple but does not handle transient
   service degradation gracefully; can overwhelm failing endpoints.
2. **Exponential backoff with jitter; max 3 retries (configurable).**
   Balances reliability without overwhelming channels; intervals tunable
   within approved bounds.

**Decision:** Option 2 — Exponential backoff with jitter, max 3 retries:
1st retry 1s + jitter, 2nd retry 5s + jitter, 3rd retry 30s + jitter.
Configurable within approved bounds per NTF-005 AC-3.

### Decision 4: Deduplication

1. **No deduplication; send every notification.** Simple but risks
   notification storms during rapid repeated events (e.g., scanning
   activity).
2. **15-minute window per incident event + channel + recipient.**
   Prevents duplicate notifications for the same incident event while
   allowing distinct events to generate separate notifications.

**Decision:** Option 2 — 15-minute deduplication window per incident event,
channel, and recipient combination (NTF-005 AC-2).

### Decision 5: Volume throttling

1. **Unlimited notification volume.** Simple but risks recipient
   exhaustion and notification fatigue.
2. **Max configurable notifications per recipient and channel per hour.**
   Cost control and recipient protection; throttle enforced with graceful
   degradation (not blocking).

**Decision:** Option 2 — Max 60 notifications/recipient/channel/hour,
configurable within approved bounds (NTF-005 AC-3). Per-hour counters with
reset logic; throttled notifications recorded as "rate_limited" status.

### Decision 6: Tenant isolation

1. **Query-level filtering only.** Adds tenant_id to WHERE clauses but
   relies on developer discipline; risk of cross-tenant leakage.
2. **Application-level isolation with `tenant_id` leading composite keys
   and indexes.** Every table indexed with `tenant_id` as leading column;
   APIs derive `tenant_id` from verified JWT claims and reject mismatches.

**Decision:** Option 2 — Application-level isolation with `tenant_id` leading
composite keys and indexes, plus mandatory tenant scoping in repositories,
API claim validation, and Redis key namespaces (common_project_rules §2.7,
ADR-0011).

### Decision 7: Credential protection

1. **Plaintext credential storage.** Simple but exposes channel credentials
   in logs and to unauthorized users; violates security requirements.
2. **Secret manager reference (never raw).** Credential_ref stored; actual
   credentials retrieved from secret manager at delivery time; never logged
   or exposed to unauthorized users.

**Decision:** Option 2 — Secret manager reference pattern (NTF-006 AC-2).
Credentials and endpoints protected; audit trail records configuration
changes without exposing secrets.

### Decision 8: Audit trail

1. **Mutable table overwrite.** Simple but loses history of configuration
   changes and delivery attempts; not compliance-ready.
2. **Append-only audit log with before/after hashes.** Every configuration
   change, delivery attempt, and status update recorded with operator,
   timestamp, and immutable hash pair; history available for review.

**Decision:** Option 2 — Append-only audit log with before/after hashes
(NTF-004, NTF-005, NTF-006 AC-5, common_project_rules §2.7).

### Decision 9: Notification → Incident coupling

1. **Tight coupling: notification delivery required before incident
   finalized.** Ensures notification integrity but blocks incident creation
   on channel outage.
2. **Loose coupling: notification is a best-effort side effect of incident
   creation.** Incident is finalized independently; notification status
   tracked separately; failures do not affect incident lifecycle.

**Decision:** Option 2 — Loose coupling per NTF-005 AC-4. Incident creation
is definitive regardless of notification delivery outcome; operators can
review delivery status via Console API catch-up contract.

## Decision

Adopt all nine decisions above as the Notification architecture.

Key rules:
- Teams only for MVP; additional channels added in Phase 2+ behind channel
  abstraction interface.
- Non-blocking delivery: try/catch at service boundary; incident creation
  proceeds regardless of notification outcome.
- Retry: exponential backoff + jitter; max 3 retries configurable within
  approved bounds.
- Deduplication: 15-minute window per incident event + channel + recipient.
- Volume throttle: max 60 notifications/recipient/channel/hour configurable.
- Tenant isolation: `tenant_id` leading composite keys and indexes; JWT
  claim derivation; reject mismatches.
- Credential protection: secret manager reference; never raw in logs.
- Audit trail: append-only with before/after hashes.
- Loose coupling: notification is best-effort side effect of incident
  creation.

## Trade-offs

- Teams-only MVP defers email/slack but simplifies integration; Phase 2+
  migration path via channel abstraction interface.
- Non-blocking delivery means some incidents may lack Teams notification;
  delivery status surfaces to operators via audit log.
- Exponential backoff adds delivery latency but prevents overwhelming
  failing endpoints; jitter prevents thundering herd on recovery.
- 15-minute deduplication window may suppress legitimate rapid alerts;
  acceptable trade-off for notification storm prevention.
- Volume throttling (60/hr) may suppress high-frequency alerts; configurable
  within approved bounds per tenant/channel.
- Application-level tenant isolation depends on developer discipline;
  mitigated by shared repository helpers and cross-tenant integration tests.
- Secret manager adds dependency but protects credentials per security
  requirements.

## Security and Failure Impact

- Cross-tenant notification access prevented by `tenant_id` isolation on
  all queries, API responses, and WS subscriptions.
- Channel credentials and endpoints protected via secret manager reference;
  never exposed in logs or to unauthorized users.
- Notification failures never block incident creation, updates, or console
  availability (NTF-005 AC-4).
- Delivery status tracked and associated with incident and channel for
  operator visibility (NTF-004).
- All configuration changes and delivery attempts recorded in immutable
  audit log with before/after hashes (NTF-006 AC-5).
- Redis ephemeral state never sole durable store for delivery status;
  PostgreSQL is system of record.

## Migration Path

- Phase 2+: Add Email (NTF-002) and Slack (NTF-F01) channel adapters behind
  the same channel abstraction interface without changing pipeline contracts.
- Phase 2+: MSP multi-tenant notification views with per-tenant channel
  ownership and MSP admin API.
- Phase 2+: Advanced throttling: per-recipient, per-channel, per-priority
  queues; dynamic rate limiting based on SLA.
- Phase 2+: Delivery analytics: heatmaps, time-to-deliver metrics,
  per-channel success rates; export to BI tools.
- Phase 2+: Per-channel templates; LLM-aided summary generation
  (non-authoritative); multilingual support.
