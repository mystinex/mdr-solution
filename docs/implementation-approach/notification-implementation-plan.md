# Notification Service — Incremental Implementation Plan (Phase 1 MVP, Microsoft Teams)

**Status:** APPROVED GATES / READY FOR IMPLEMENTATION (MVP).
**Owner:** `@backend-engineer` (core), with `@mdr-contract` (contracts), `@frontend-engineer` (console notification UI), `@integration-test-engineer` (E2E).
**Scope:** Microsoft Teams notification delivery, preferences, throttling, deduplication, delivery status, channel configuration, audit, console notification API/WS + catch-up. Non-blocking side effect of incident creation. Does **not** compute risk or build incidents.

---

## 0. Three-Gate Check (Mandatory)

| Gate | Artifact | Status |
| :--- | :--- | :--- |
| **Gate 1 — Requirements** | `docs/requirements/components/NTF_Notification_Requirements.md` (NTF-001, NTF-003..006; NTF-002/NTF-F01 future) | APPROVED - ALL PHASES (2026-11-18) |
| **Gate 2 — Architecture** | `docs/architecture/NTF_Notification_Architecture.md` (v1.0); `docs/adr/ADR-0015-notification-design-decisions.md` | APPROVED - ALL PHASES (Gate 2 2026-11-19) |
| **Gate 3 — Contracts** | `contracts/pipeline/notification*`, `delivery-status`, `channel-configuration`, `notification-audit-log`, `teams-webhook-payload`, `volume-throttle`, `contracts/api/openapi.json` (0.5.0) | APPROVED - PHASE 1 MVP (`contracts/GATE3_READINESS.md`, 2026-11-30) |

**Gate 3 status:** Approved and locked. `notification-preferences` v1.0.0 is **tenant-scoped**; `notification` v0.2.0; `delivery-status` v0.2.0; `channel-configuration` v0.2.0; `notification-audit-log` v0.3.0; OpenAPI 0.5.0. The former delta register O.1-O.4/O.6 is **resolved** (§11); only **O.5** (PostgreSQL manifest/DDL drift) remains, owned by `@backend-engineer` as a forward-only migration (N10).

If any gate is missing/unapproved, stop and run `/requirement`, `/design`, or `/contract` first. Do not invent schemas.

---

## 1. Scope & Boundaries

**In scope (MVP):**
- Consume `mdr.notifications.dispatch` after incident persistence; non-blocking try/catch.
- Tenant-scoped preferences (severity/channel/event-type filters, recipients, quiet hours).
- Volume throttle (60/recipient/channel/hour, configurable) + 15-min dedup.
- Microsoft Teams delivery via canonical `teams-webhook-payload` (MessageCard-style, escaped, no secrets).
- Retry with exponential backoff + jitter (1s/5s/30s, max 3); DLQ on exhaustion.
- Append-only delivery status; immutable hash-chained audit.
- Channel configuration with `secret_ref`; test notification.
- Console notification API + WS push + durable catch-up.

**Out of scope (handed off):**
- Risk scoring -> `riskscoring-implementation-plan.md`.
- Incident building/lifecycle -> `incidentbuilder-implementation-plan.md`.
- Email/Slack (NTF-002/NTF-F01), MSP views, advanced throttling -> Phase 2+.

**Boundaries:** Notification is a best-effort side effect (ADR-0015 D9); never mutates incident state. Incident/risk contracts are authoritative.

---

## 2. Dependencies

| Dependency | Provided by | Used in |
| :--- | :--- | :--- |
| `mdr.notifications.dispatch` (cg.notification-dispatch), published post-persistence | `incidentbuilder-implementation-plan.md` (IB-6) | N1 |
| PostgreSQL `0001_init.sql` notification tables (6) | `db/migrations/0001_init.sql` | N2, N3, N7, N8, N10 |
| Redis AOF + canonical notification namespaces/streams | `redis-key-layout`, ADR-0007/0022 | N1, N3, N4, N5 |
| Teams webhook URL + `secret_ref` in secret manager | ADR-0015 D7 | N6, N7 |
| Console auth/RBAC + WS ticket/catch-up | `console-ui-backend-layer-implementation-plan.md` H1/H2 | N9 |
| Observability baseline (structlog/OTel/Prometheus) | common_project_rules §2.7 | all |

---

## 3. Milestones (`N0` - `N11`)

### N0 — Contract & Environment Foundation
**Owner:** `@mdr-contract` (verify) + `@backend-engineer`.
- Confirm Gate 3 locked; consume canonical schemas only; do **not** author/regenerate schemas.
- Confirm Teams payload contract (`teams-webhook-payload`) — no HMAC signing (Teams incoming webhooks are unsigned).
- Confirm/record the console WS fan-out channel (or catch-up-only fallback) with `@mdr-architect`.
- Add CI fixture validation for notification/API/persistence fixtures.
- **Req:** NTF-001, NTF-003..006.
- **Contracts:** all notification pipeline + API + persistence contracts.
- **Acceptance:** Contracts confirmed; WS channel decision recorded; fixtures validate.

### N1 — Notification Service Core Orchestrator
**Owner:** `@backend-engineer`.
- Consume **`mdr.notifications.dispatch`** as consumer group **`cg.notification-dispatch`** via broker-agnostic `MessageBroker`, `tenant_id` scoping, idempotency, post-persistence ack.
- Orchestrate: preferences -> throttling -> dedup -> Teams delivery -> delivery status -> WS push; wrap pipeline in try/catch **non-blocking** boundary.
- Consume `notification` + `incident-notification-frame` contracts.
- Tests: happy path, non-blocking failure, idempotent replay, cross-tenant filtering.
- **Req:** NTF-001, NTF-004 AC-4, NTF-005 AC-4.
- **Contracts:** `notification`, `incident-notification-frame`, `messaging/messaging-envelope`.
- **Acceptance:** Incidents trigger notification flow without blocking; result always returned.

### N2 — Delivery Status Service
**Owner:** `@backend-engineer`.
- PostgreSQL durable SoR for per-channel delivery status; **append-only inserts** (`record_attempt`, `mark_delivered`, `mark_failed` are new rows; no UPDATE), `get_by_incident`.
- Use `delivery-status` (incident_id + channel + recipient required).
- Tests: append-only shape, retrieve by incident/tenant, terminal statuses.
- **Req:** NTF-004 AC-1/2, NTF-005 AC-5.
- **Contracts:** `delivery-status`, `notification`.
- **Acceptance:** Delivery success/failure associated with incident + channel + recipient; append-only.

### N3 — Preferences Service
**Owner:** `@backend-engineer`.
- Tenant-scoped preferences: severity filter, channel enable/disable, recipient management, event-type filter, quiet hours; Redis cache 5-min TTL `tenant:{tenant_id}:notif:pref:{channel}`.
- Preferences unavailable -> default send-all (non-blocking, degraded surfaced).
- Tests: severity/channel filters, disabled channel, recipients, cache/expiry, unavailable default.
- **Req:** NTF-003 AC-1/2/3/4.
- **Contracts:** `notification-preferences`, `persistence/redis-key-layout`.
- **Acceptance:** Tenant-scoped preferences drive send/no-send; degrade safely.

### N4 — Volume Throttling Service
**Owner:** `@backend-engineer`.
- Redis counters `tenant:{tenant_id}:notif:throttle:{channel}:{recipient}:{window}`, max 60/recipient/channel/hour configurable within bounds; `rate_limited` status on exceed.
- Tests: below/at/above limit; other recipients unaffected; counter reset.
- **Req:** NTF-005 AC-3.
- **Contracts:** `volume-throttle`, `notification`, `persistence/redis-key-layout`.
- **Acceptance:** Volume capped with `rate_limited` recorded.

### N5 — Deduplication Service
**Owner:** `@backend-engineer`.
- Redis dedup `tenant:{tenant_id}:notif:dedup:{incident_id}:{channel}:{recipient}` with 15-min TTL.
- Tests: first not duplicate; second within window suppressed; window expiry allows.
- **Req:** NTF-005 AC-2.
- **Contracts:** `notification`, `persistence/redis-key-layout`.
- **Acceptance:** No duplicate notification per incident event + channel + recipient within 15 min.

### N6 — Teams Webhook Adapter
**Owner:** `@backend-engineer`.
- Render canonical `teams-webhook-payload` (JSON-safe, escaped untrusted incident text, no secrets/credentials).
- Retry transient 4xx/5xx with exponential backoff + jitter (1s/5s/30s, max 3); permanent failure -> `status="failed"`; exhausted deliveries -> `mdr.dlq` via DLQ envelope.
- Tests: payload conformance/safety, retry/backoff, failure terminal state, DLQ routing.
- **Req:** NTF-001 AC-1/2/3/4, NTF-006 AC-2.
- **Contracts:** `teams-webhook-payload`, `notification`, `dlq-envelope`, `messaging/messaging-envelope`.
- **Acceptance:** Validated Teams delivery with retry/DLQ resilience.

### N7 — Channel Configuration Service
**Owner:** `@backend-engineer` + `@frontend-engineer` (admin UI wiring).
- Tenant-scoped channel/recipient create/modify/disable; `secret_ref` resolution; test notification; authorization; audit (NTF-006).
- Tests: CRUD, secret_ref (no raw secrets), test send, RBAC, audit.
- **Req:** NTF-006 AC-1/2/3/4/5.
- **Contracts:** `channel-configuration`, `notification-audit-log`, `api/channel-configuration-list-response`, `api/notification-test-request`.
- **Acceptance:** Secure tenant-scoped channel/recipient config with test + audit.

### N8 — Audit Service
**Owner:** `@backend-engineer`.
- Append-only hash-chained `notification-audit-log` (`prev_hash`/`entry_hash`, `before_hash`/`after_hash`, `incident_id`/`event_id`, no secrets).
- Tests: chain integrity/tamper evidence, before/after hashes, no-secret logging.
- **Req:** NTF-004 AC-4, NTF-005 AC-5, NTF-006 AC-5.
- **Contracts:** `notification-audit-log`.
- **Acceptance:** Immutable, verifiable audit trail.

### N9 — Console Notification API/WS + Catch-Up
**Owner:** `@backend-engineer` + `@frontend-engineer`.
- Expose approved endpoints: `GET /api/v1/notifications`, `GET/PUT /api/v1/admin/notifications` (preferences), `PUT /api/v1/admin/notifications` (dispatch), `POST /api/v1/notifications` (dispatch), `POST /api/v1/admin/notifications/test`, `GET/POST /api/v1/admin/notification-channels`, `PUT /api/v1/admin/notification-channels/{channel_config_id}`.
- WS: `/api/v1/ws/ticket` + `/api/v1/ws`; `incident-notification-frame`/`console-ws-frame`; catch-up via `notification-catchup`/`console-ws-catchup` backed by `mdr.console_notification_log`; `catchup_truncated` -> full refresh.
- Tests: endpoint/WS schema conformance, catch-up replay/truncation, RBAC, tenant scoping.
- **Req:** NTF-004 AC-3, NTF-006 AC-4, API-005.
- **Contracts:** `api/openapi.json`, `notification-list-response`, `notification-catchup`, `notification-dispatch-request`, `notification-test-request`, `api/console-ws-frame`, `api/console-ws-catchup`, `pipeline/incident-notification-frame`.
- **Acceptance:** Authorized users review status/preferences; real-time + catch-up works.

### N10 — DB Readiness & O.5 Delta Migration
**Owner:** `@backend-engineer`.
- Verify the six tables in `0001_init.sql` (`notifications`, `delivery_status`, `notification_preferences`, `channel_configurations`, `notification_audit_log`, `console_notification_log`). Do **not** create a separate `0001_notification_tables.sql`.
- Apply forward-only delta (contract authoritative) + update manifest:
  - `notifications`: `channel_type`->`channel`, `attempt`->`attempts`;
  - `delivery_status`: `status_id`->`delivery_id`, `attempted_at`->`occurred_at`;
  - `channel_configurations`: `channel_id`->`channel_config_id`, `channel_type`->`channel`, `credential_ref`->`secret_ref`, `is_enabled`->`enabled`;
  - `notification_audit_log`: `operator`->`actor`, `details`->`detail`.
- Tests: migration idempotency, DDL/manifest conformance, tenant indexes.
- **Req:** all NTF.
- **Contracts:** `persistence/postgres-schema` + manifest, all notification schemas.
- **Acceptance:** DDL conforms to contracts; tenant-leading composite indexes present.

### N11 — Tests & Regression
**Owner:** `@unit-test-engineer` + `@integration-test-engineer`.
- Unit: preferences/throttle/dedup/audit chain/payload safety/model conformance/severity ordering.
- Integration: incident -> notification -> status -> WS; non-blocking failure; cross-tenant isolation; retry/backoff; dedup; throttle; DLQ.
- Regression: UC-01..UC-06 synthetic incidents produce verifiable notification + delivery-status outputs.
- Golden fixtures: `contracts/fixtures/pipeline/notification/golden/<uc-id>/` (`incident.json`, `notification.json`, `delivery-status.json`).
- **Req:** NTF-001..006, DET-010, OBS-004.
- **Contracts:** all notification fixtures.
- **Acceptance:** Unit + integration + regression pass; cross-tenant isolation verified.

---

## 4. Contract -> Milestone Map

| Task | Input contract(s) | Output contract(s) |
| :--- | :--- | :--- |
| N0 | All notification/API/persistence schemas | Validated contract set |
| N1 | `notification`, `incident-notification-frame`, `messaging/messaging-envelope` | Orchestrated notification flow |
| N2 | `delivery-status`, `notification` | Append-only delivery records |
| N3 | `notification-preferences`, `redis-key-layout` | Preference decision |
| N4 | `volume-throttle`, `notification` | Throttle decision / `rate_limited` |
| N5 | `notification`, `redis-key-layout` | Suppressed duplicates |
| N6 | `teams-webhook-payload`, `notification`, `dlq-envelope` | Validated Teams payload + DLQ |
| N7 | `channel-configuration`, `notification-audit-log` | Channel/recipient config + audit |
| N8 | `notification-audit-log` | Immutable hash-chained audit |
| N9 | `api/openapi.json`, `notification-list-response`, `notification-catchup`, `console-ws-*`, `incident-notification-frame` | REST/WS notification surface |
| N10 | All above + `persistence/postgres-schema` manifest | DDL (baseline + delta) |
| N11 | `contracts/fixtures/pipeline/notification*`, `contracts/fixtures/api/*notification*` | Test artifacts |

### Canonical contracts (authoritative)

`contracts/pipeline/notification.schema.json`, `delivery-status.schema.json`, `notification-preferences.schema.json`, `notification-audit-log.schema.json`, `teams-webhook-payload.schema.json`, `volume-throttle.schema.json`, `channel-configuration.schema.json`, `incident-notification-frame.schema.json`; `contracts/api/notification-list-response.schema.json`, `notification-catchup.schema.json`, `notification-dispatch-request.schema.json`, `notification-test-request.schema.json`, `channel-configuration-list-response.schema.json`, `console-ws-frame.schema.json`, `console-ws-catchup.schema.json`, `console-ws-ticket.schema.json`; `contracts/persistence/redis-key-layout.schema.json`; `contracts/messaging/messaging-envelope.schema.json`.

---

## 5. Prerequisites

- [ ] Gates 1-3 approved.
- [ ] Incident builder publishes `mdr.notifications.dispatch` after persistence.
- [ ] PostgreSQL reachable; `0001_init.sql` applied (6 notification tables present).
- [ ] Redis + AOF; `cg.notification-dispatch`; canonical throttle/dedup/pref namespaces with TTLs.
- [ ] Teams webhook URL provisioned; `secret_ref` in secret manager (never raw).
- [ ] Console auth/RBAC + WS ticket/catch-up available.
- [ ] Observability baseline; no hardcoded secrets.

---

## 6. Acceptance Traceability

| Task | Requirements | Key AC | Contracts |
| :--- | :--- | :--- | :--- |
| N1 | NTF-001, NTF-004, NTF-005 | Incident triggers Teams; non-blocking | notification, frame, messaging |
| N2 | NTF-004 AC-1/2, NTF-005 AC-5 | Status associated with incident+channel; append-only | delivery-status |
| N3 | NTF-003 AC-1..4 | Severity/channel/recipient prefs; tenant-scoped | notification-preferences |
| N4 | NTF-005 AC-3 | 60/recipient/channel/hour; `rate_limited` | volume-throttle |
| N5 | NTF-005 AC-2 | No duplicate within 15-min window | notification, redis layout |
| N6 | NTF-001 AC-1..4, NTF-006 AC-2 | Teams delivery; summary/severity/risk; no secrets | teams-webhook-payload |
| N7 | NTF-006 AC-1..5 | Secure channel/recipient config; test; audited | channel-configuration |
| N8 | NTF-004 AC-4, NTF-005 AC-5, NTF-006 AC-5 | Append-only audit; before/after hashes | notification-audit-log |
| N9 | NTF-004 AC-3, API-005 | Review status; catch-up; WS push | api/openapi, notification-catchup |
| N10 | All NTF | Tables present; tenant indexes; drift closed | postgres manifest |
| N11 | All NTF | Unit+integration+regression pass | fixtures |

**DoD:** builds + lint + type-check clean; consumes only listed contracts; structured logs with `tenant_id`/`trace_id`/`event_id`; no incident mutation; `delivery_status`/audit append-only (no UPDATE/DELETE); payloads validate in tests.

---

## 7. Test Strategy

### 7.1 Golden fixtures
- `contracts/fixtures/pipeline/notification/golden/<uc-id>/` with `incident.json`, `notification.json`, `delivery-status.json`; one per UC-01..UC-06 (malware, suspicious auth, account changes, persistence, Defender changes, Security log clearing). Validate in CI.
- API fixtures: `contracts/fixtures/api/*notification*`, `channel-configuration-list-response`, `console-ws-*`.

### 7.2 Unit
- Preferences filtering (below min blocked, disabled channel blocked, unavailable -> send-all).
- Throttle thresholds; dedup first/second; delivery-status shape (append-only).
- Audit hash chain integrity; Teams payload JSON-safe (no secrets); payload hash stable.
- `NotificationCreate` validation; `IncidentNotificationFrame` validation.
- Severity ordering: `Unknown` < `Informational`; `Other` last and never silently promoted; `Informational`<`Low`<`Medium`<`High`<`Critical`<`Fatal`.

### 7.3 Integration
- Incident -> notification -> status -> WS end-to-end; result always returned (non-blocking).
- Failure never blocks: exception -> status `error`/`failed`, pipeline continues.
- Retry 1s/5s/30s max 3; dedup suppression; throttle >60/hr -> `rate_limited`.
- Cross-tenant dedup/throttle isolation; delivery status retrievable by incident + tenant.
- Dispatch published to `mdr.notifications.dispatch` (Redis `xadd`); WS frame pushed on status change.

### 7.4 Failure / DLQ
- Teams 4xx/5xx -> retry 3x; permanent -> `failed`; incident unaffected.
- Exhaustion -> `failed` + audit; dedup skip; throttle `rate_limited`.
- Preferences unavailable -> send-all; secret manager unavailable -> block config changes, cached creds briefly.
- Cross-tenant mismatch -> reject at ingress + audit; config invalid -> reject + retain prior.

---

## 8. Failure Modes & Degraded Behavior

| Failure Mode | Behavior | Delivery Status |
| :--- | :--- | :--- |
| Teams 4xx/5xx | Retry 3x backoff + jitter | `failed` after exhaustion |
| Retry exhaustion | Stop retries | `failed` |
| 15-min dedup | Skip duplicate | suppressed |
| Tenant violation | Reject at ingress; audit | N/A |
| Preferences unavailable | Send-all default; degraded | `pending` |
| Volume exceeded | Throttle | `rate_limited` |
| Secret manager unavailable | Block config changes; cached creds briefly | `failed` |
| All failures | try/catch boundary; incident unaffected | N/A |

---

## 9. Common Project Rules Compliance

- §2.1: Gold incidents only; notification is a side effect, not incident mutation.
- §2.2: UTC; propagate `tenant_id`/`trace_id`/`idempotency_key`/`event_id`.
- §2.3: downstream of Incident Builder; no reimplementation.
- §2.4: non-blocking/optional; failure never blocks deterministic processing.
- §2.5: carries `risk_score` but never computes it.
- §2.6: independent best-effort side effect of unified incident building.
- §2.7: tenant isolation; untrusted input escaped; no hardcoded secrets; audit separate from telemetry.

---

## 10. Design Decisions (ADR-0015)

| # | Decision | Chosen |
| :--- | :--- | :--- |
| D1 | Channel priority | Microsoft Teams only (MVP) |
| D2 | Failure handling | Non-blocking try/catch |
| D3 | Retry | Exponential backoff + jitter, max 3 |
| D4 | Deduplication | 15-min window per incident event + channel + recipient |
| D5 | Volume throttle | 60/recipient/channel/hour configurable |
| D6 | Tenant isolation | `tenant_id` leading keys/indexes + JWT claims |
| D7 | Credential protection | Secret manager reference (never raw) |
| D8 | Audit | Append-only with before/after hashes |
| D9 | Coupling | Loose/best-effort side effect |

---

## 11. Resolved Gate-3 Delta Register (history)

| # | Gap | Resolution |
| :-- | :--- | :--- |
| O.1 | API write surface | **Resolved** - OpenAPI 0.5.0 exposes dispatch/test/preferences/channel CRUD |
| O.2 | Teams payload + audit hashes | **Resolved** - payload conforms; audit has before/after + incident/event ids |
| O.3 | Preferences scope | **Resolved** - tenant-scoped v1.0.0 (breaking) |
| O.4 | Redis namespaces | **Resolved** - canonical `tenant:{tenant_id}:notif:{dedup|throttle|pref}:...` |
| O.5 | DDL/manifest drift | **Open** - forward-only delta (N10) |
| O.6 | Stale NTF-008 | **Resolved** - remapped to NTF-004 AC-3 / API-005 |

---

## 12. Open Items & Handoffs

1. **WS fan-out channel:** record concrete Redis pub/sub channel or catch-up-only fallback.
2. **Teams mechanism:** incoming webhook vs Graph API for MVP (architecture open item); current contract assumes incoming webhook payload.
3. **Handoffs:** consumes incidents from `mdr.notifications.dispatch`; console UI consumes N9 API/WS; notification never mutates incident.

---

## 13. Deferred (Phase 2+)

- Email (NTF-002), Slack (NTF-F01) behind channel abstraction.
- MSP per-tenant channel ownership/views.
- Advanced throttling (per-priority, SLA dynamic) and delivery analytics.
- Per-channel templates; LLM-aided (non-authoritative) summaries; multilingual.
- RLS; cross-region replication; long-retention replay.
