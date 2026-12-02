# Gate 3 Readiness — Phase 1 (Windows MVP)

- **Status:** APPROVED — GATE 3 LOCKED (approved 2026-11-30)
- **Date:** 2026-11-30
- **Scope:** Phase 1 (Windows MVP) canonical contracts in `contracts/`.
- **Decision:** Gate 3 is satisfied. `/implement` and `/rag-implement` are unlocked.

---

## 1. Gate pre-flight

- **Gate 1 (requirements):** present and approved (`docs/requirements/`, incl. `NTF_Notification_Requirements.md`).
- **Gate 2 (architecture):** present and approved (`docs/architecture/`, ADRs 0001–0033).
- **Gate 3 (contracts):** approved in this pass.

## 2. Approval summary

The notification contract set was revised to match the approved architecture and
then approved:

| Gap | Resolution | Status |
| :--- | :--- | :--- |
| **O.3** Preferences scope conflict | `notification-preferences.schema.json` v1.0.0 is **tenant-scoped** (`preference_id`, `severity_filters`, `channel_filters`, `recipients[]`, `updated_by`) per NTF-003 AC2 and NTF Notification Architecture 7.3. Breaking, with migration note. | Approved |
| **O.4** Redis preference cache scope | `notification_preference_cache` key is `tenant:{tenant_id}:notif:pref:{channel}`. | Approved |
| **O.2** Audit fields | `notification-audit-log.schema.json` v0.3.0 adds `incident_id` / `event_id`; retains `before_hash` / `after_hash`. | Approved |
| **NTF-001 AC2** | `notification.schema.json` v0.2.0 requires `severity` and `risk_score`. | Approved |
| **NTF-004 AC2** | `delivery-status.schema.json` v0.2.0 requires `incident_id` / `recipient`, adds `delivered_at`. | Approved |
| **NTF-006 / §7.4** | `channel-configuration.schema.json` v0.2.0 adds `recipients[]`, `is_default`, `created_by`, `updated_by`, `created_at`. | Approved |
| **O.1** API write surface | `openapi.json` v0.5.0 records the preferences model change. | Approved |
| **O.6** Stale traceability | `notification-list-response.schema.json` cites `NTF-004 AC-3, API-005`. | Approved |

All canonical schemas under `contracts/` now carry
`x-contract-status: "APPROVED - PHASE 1 MVP"`; **0** documents remain
`PROPOSED - AWAITING CONTRACT APPROVAL`.

### Approved documents in this pass

- `contracts/api/openapi.json` (0.5.0)
- `contracts/api/notification-dispatch-request.schema.json` (0.1.0)
- `contracts/api/notification-test-request.schema.json` (0.1.0)
- `contracts/api/channel-configuration-list-response.schema.json` (0.1.0)
- `contracts/pipeline/notification-preferences.schema.json` (1.0.0, breaking)
- `contracts/pipeline/notification.schema.json` (0.2.0)
- `contracts/pipeline/delivery-status.schema.json` (0.2.0)
- `contracts/pipeline/channel-configuration.schema.json` (0.2.0)
- `contracts/pipeline/notification-audit-log.schema.json` (0.3.0)

### Fixture coverage closed in this pass

- `fixtures/pipeline/config/detection-content-config.valid-full.json`
- `fixtures/pipeline/config/sensitive-accounts.valid-minimal.json`
- `fixtures/pipeline/config/defender-weakening-criteria.valid-minimal.json`
- `fixtures/pipeline/rag/attck-knowledge-ref.valid-minimal.json`

## 3. Open hand-off (not a contract change)

| Gap | Owner / Action |
| :--- | :--- |
| **O.5** Postgres manifest/DDL drift for notification tables (`channel_type` vs `channel`, `attempt` vs `attempts`, `status_id`/`attempted_at` vs `delivery_id`/`occurred_at`, `operator`/`details` vs `actor`/`detail`, channel `credential_ref`/`is_enabled` vs `secret_ref`/`enabled`, missing typed `risk_score` on delivery status) | `@backend-engineer`: forward-only delta migration under `backend_align_to_contract`. Contracts remain authoritative. |

See `docs/implementation-approach/contract-review-design-and-implementation-plan.md` for the full
coverage matrix and classifications.

## 4. Validation evidence (2026-11-30)

- Fixtures validated against canonical schemas: **385**, mismatches **0**.
- Fixtures skipped (no direct schema binding; unchanged): **13** (`common/` `$defs` fixtures + 6 golden Silver/Gold pairs).
- `postgres-schema.manifest.json` vs `postgres-schema.schema.json`: **0 errors**.
- `dto-conformance-map.json` vs `dto-conformance.schema.json`: **0 errors**.
- OpenAPI `$ref` resolution: **246 refs / 77 unique, 0 missing**.
- JSON parse check across `contracts/**/*.json`: **0 errors**.
- Unresolved open questions / `PROPOSED` markers: **0**.

## 5. Implementation entry checklist

1. Author forward-only migrations in `db/migrations/` from the manifest; treat `0001_init.sql` as the projection baseline and apply the O.5 notification delta.
2. Align backend DTOs to `contracts/dto/dto-conformance-map.json` before wiring ingestion/API handlers.
3. Implement API routes against `contracts/api/openapi.json` (auth, incidents/audit, evidence, agents/devices, detection content import/export, notifications, WS).
4. Wire messaging against `contracts/messaging/messaging-envelope.schema.json` and `contracts/pipeline/dlq-envelope.schema.json`.
5. Run unit + integration validation (schema fixtures, E2E pipeline, DLQ/retry, cross-tenant isolation) before release gates.

Gate 3 is locked. `/implement` and `/rag-implement` may start.
