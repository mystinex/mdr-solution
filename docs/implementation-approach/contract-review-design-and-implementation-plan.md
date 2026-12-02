# Contract Review — Design & Implementation Plan Alignment

- **Date:** 2026-11-30
- **Reviewer role:** `@mdr-contract`
- **Scope:** Phase 1 (Windows MVP) canonical contracts in `contracts/`
- **Inputs:** `docs/requirements/`, `docs/architecture/`, `docs/adr/`, `docs/implementation-approach/`

Gate 1 (requirements) and Gate 2 (architecture) were verified as present and
approved before this review. Contracts remain the single source of truth; where
the design and a contract disagreed, the contract was corrected to match the
approved architecture, and DDL/DTO drift was handed to `@backend-engineer` as a
forward-only migration.

---

## 1. Coverage matrix vs implementation plans

| Plan | Referenced contracts | Result |
| :--- | :--- | :--- |
| Agent/Gateway | `agent-ws-frame`, `agent-registration-*`, `device-profile`, `agent-policy-update`, `agent-ack`, `agent-health-report`, `agent-resource-metrics`, `agent-command`, `silver-envelope`, `messaging-envelope`, `dlq-envelope`, `common/definitions`, `iam/agent-enrollment-credential` | All present. No changes required. |
| Event/Detection | `event-template`, `pattern-map`, `pattern-template`, `correlation-map`, `correlation-template`, `correlation-signal`, `correlation-window-state`, `detection-finding`, `quarantine-record`, `risk/risk-assessment`, `rag/rag-output-envelope`, `incident` | All present, incl. RAG R1 amendments (`classification_reason`, `os_type`, `tokens_used`/`token_budget`). No changes required. |
| Console/API | `openapi.json` plus incident/evidence/detection-content/notification API schemas | Present; `openapi.json` bumped to 0.5.0 for the notification preferences model. |
| Notification | `notification`, `notification-preferences`, `delivery-status`, `channel-configuration`, `notification-audit-log`, `teams-webhook-payload`, `volume-throttle`, notification API schemas | Set was incomplete/inconsistent; corrected in this pass (see §2). |
| RAG | `rag-retrieval-request/response`, `rag-output-envelope`, `model-metadata`, `knowledge-base-version`, `attck-knowledge-ref` | All present. No changes required. |

---

## 2. Notification delta register

| ID | Finding | Assessment / Resolution |
| :--- | :--- | :--- |
| O.1 | API write surface | Resolved: `openapi.json` exposes dispatch, test, preferences, and channel CRUD endpoints. Now 0.5.0. |
| O.2 | Teams payload + audit hashes | Teams payload conforms to plan §L.5. Audit log retains required `before_hash`/`after_hash`; v0.3.0 adds `incident_id`/`event_id`. |
| O.3 | Preferences model | **Blocking conflict resolved.** Contract was per-user; architecture §7.3 / NTF-003 AC2 / DDL are tenant-scoped. Contract is now **tenant-scoped** (breaking v1.0.0) and fixtures rewritten. |
| O.4 | Redis namespaces | Resolved: `notification_preference_cache` key changed to `tenant:{tenant_id}:notif:pref:{channel}`. |
| O.5 | DDL/manifest drift | Not a contract change. Handed to `@backend-engineer` as a forward-only delta migration (§5). |
| O.6 | NTF-008 traceability | Resolved: stale `NTF-008` reference replaced with `NTF-004 AC-3, API-005`. |

### Additional corrections

- `notification.schema.json`: `severity` and `risk_score` are now required (NTF-001 AC2).
- `delivery-status.schema.json`: `incident_id` and `recipient` required; `delivered_at` added (NTF-004 AC2, dedup/throttle association).
- `channel-configuration.schema.json`: `recipients[]`, `is_default`, `created_by`, `updated_by`, `created_at` added (§7.4).
- `channel-configuration-list-response.valid-full.json` and `notification-list-response.valid-full.json` fixtures updated to satisfy the strengthened contracts.

---

## 3. Change classification

| Document | Version | Class | Notes |
| :--- | :--- | :--- | :--- |
| `pipeline/notification-preferences.schema.json` | 0.1.0 → 1.0.0 | **Breaking** | Per-user → tenant-scoped model. Migration: one preference set per tenant keyed by `tenant_id`. |
| `pipeline/notification.schema.json` | 0.1.0 → 0.2.0 | Additive (required fields) | `severity`, `risk_score` required pre-implementation. |
| `pipeline/delivery-status.schema.json` | 0.1.0 → 0.2.0 | Additive (required fields) | `incident_id`, `recipient` required; `delivered_at` optional. |
| `pipeline/channel-configuration.schema.json` | 0.1.0 → 0.2.0 | Additive | `recipients[]` required; lifecycle metadata optional. |
| `pipeline/notification-audit-log.schema.json` | 0.2.0 → 0.3.0 | Additive | `incident_id`, `event_id` optional. |
| `api/openapi.json` | 0.4.0 → 0.5.0 | Breaking (preferences) + additive | Reflects all above. |
| `fixtures/persistence/redis-key-layout.valid-full.json` | 1.1.0 → 1.2.0 | Non-breaking instance update | Tenant-scoped preference cache key. |
| `api/notification-list-response.schema.json` | 0.1.0 | Description-only | Traceability fix. |

All 9 changed/proposed schemas carry `x-contract-status: "PROPOSED - AWAITING CONTRACT APPROVAL"`.

---

## 4. Files changed

Contracts:
- `contracts/pipeline/notification-preferences.schema.json`
- `contracts/pipeline/notification.schema.json`
- `contracts/pipeline/delivery-status.schema.json`
- `contracts/pipeline/channel-configuration.schema.json`
- `contracts/pipeline/notification-audit-log.schema.json`
- `contracts/api/openapi.json`
- `contracts/api/notification-list-response.schema.json`

Fixtures:
- `contracts/fixtures/pipeline/notification-preferences.{valid-minimal,valid-full,invalid-bad-severity-filter,invalid-missing-recipients,invalid-bad-channel-filter}.json` (removed `invalid-bad-min-severity.json`)
- `contracts/fixtures/pipeline/notification.{valid-minimal,valid-full}.json`
- `contracts/fixtures/pipeline/delivery-status.{valid-minimal,valid-full}.json`
- `contracts/fixtures/pipeline/channel-configuration.{valid-minimal,valid-full}.json`
- `contracts/fixtures/pipeline/notification-audit-log.valid-full.json`
- `contracts/fixtures/api/channel-configuration-list-response.valid-full.json`
- `contracts/fixtures/api/notification-list-response.valid-full.json`
- `contracts/fixtures/persistence/redis-key-layout.valid-full.json`

Reports:
- `contracts/GATE3_READINESS.md` (rewritten)
- `docs/implementation-approach/contract-review-design-and-implementation-plan.md` (this file)

---

## 5. Hand-off to `@backend-engineer` (O.5)

Policy: `backend_align_to_contract`. Write one forward-only migration; do not edit contracts for these.

| Table | Manifest / DDL today | Contract expectation |
| :--- | :--- | :--- |
| `notifications` | `channel_type`, `attempt` (singular) | `channel`, `attempts` |
| `delivery_status` | `status_id`, `attempted_at`; no `recipient` column | `delivery_id`, `occurred_at`, `recipient` required |
| `notification_preferences` | `preference_id`, `severity_filters`, `channel_filters`, `recipients`, `updated_by` | Matches new tenant-scoped contract (no change needed if columns are kept) |
| `channel_configurations` | `channel_id`, `channel_type`, `credential_ref`, `is_enabled` | Contract uses `channel_config_id`, `channel`, `secret_ref`, `enabled` (additive/alias columns or view mapping) |
| `notification_audit_log` | `operator`, `details` | Contract uses `actor`, `detail`; add `event_id`/`incident_id` already present in DDL |

`postgres-schema.manifest.json` should be updated together with the migration so
DDL and manifest stay in lock-step.

---

## 6. Validation evidence (2026-11-30)

- Fixtures validated: **381**, mismatches **0** (valid accepted, invalid rejected).
- Skipped (no direct schema binding, unchanged): **13** — `common/` `$defs` fixtures and 6 golden Silver/Gold pairs.
- `postgres-schema.manifest.json` vs schema: **0 errors**.
- `dto-conformance-map.json` vs schema: **0 errors**.
- OpenAPI `$ref` resolution: **246 refs / 77 unique / 0 missing**.
- JSON parse across `contracts/**/*.json`: **0 errors**.

---

## 7. Gate 3 status

**APPROVED — 2026-11-30.** All canonical schemas carry
`x-contract-status: "APPROVED - PHASE 1 MVP"`; 0 documents remain `PROPOSED`.
Gate 3 is locked and `/implement` + `/rag-implement` are unlocked. The O.5 DDL
alignment in §5 remains an implementation entry task owned by
`@backend-engineer`.
