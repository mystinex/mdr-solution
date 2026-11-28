# Gate 3 Readiness — Phase 1 (Windows MVP)

- **Status:** APPROVED — GATE 3 UNLOCKED for implementation
- **Date:** 2026-11-28
- **Scope:** Contract, API, SQL schema/migration, and DTO-conformance artifacts for the Phase 1 (Windows MVP). No application source under `backend/src` was created or modified.

Gate 3 (`/contract`) is satisfied. `/implement` and `/rag-implement` may start.

---

## 1. Contract layer

- All canonical JSON Schemas under `contracts/` carry `x-contract-status: "APPROVED - PHASE 1 MVP"`.
- Zero documents remain `PROPOSED - AWAITING CONTRACT APPROVAL`.
- Valid-minimal, valid-full, and invalid fixtures exist for the schemas relevant to Gate 3; all fixtures validate against their schemas (see §5).

## 2. SQL schema and migration

The previously empty persistence gap is closed at the contract layer:

| Artifact | Purpose |
| :--- | :--- |
| `contracts/persistence/postgres-schema.manifest.json` | Phase 1 instance of the approved `postgres-schema.schema.json`: **45 tables**, **3 time-range-partitioned** (Gold events, findings, agent health). Validates with **0 errors**. |
| `db/migrations/0001_init.sql` | Forward-only physical projection of the manifest (PostgreSQL 16): schema `mdr`, enums-as-text, JSONB payloads, typed tenant-scoped keys, partition DDL, indexes (btree/GIN/HNSW), FKs, and immutability triggers. |
| `contracts/persistence/postgres-schema.schema.json` | Bumped to `0.1.1` to record the populated manifest + DDL projection (no shape change). |

Key invariants encoded in the DDL:

- `tenant_id` leads every tenant-scoped primary key and composite index (ADR-0011).
- Immutable/append-only tables reject `UPDATE`/`DELETE` via `mdr.reject_mutation()` triggers (ADR-0009).
- Audit tables carry `prev_hash`/`entry_hash` columns; hash-chain linkage is written by the application audit writer (no trigger-computed chain in MVP).
- Gold `ocsf_event` is a JSONB payload; downstream output stays in `pipeline_context`.
- Time-range partitions (monthly + `DEFAULT`) support retention by partition drop (DAT-002).
- Prerequisites: PostgreSQL 16+, `pgcrypto`, `pgvector` (`vector(768)`), `btree_gin`.
- Physical DDL must not drift from the manifest; future changes are new forward-only migrations.

## 3. API gaps closed

`contracts/api/openapi.json` bumped to `0.2.0` (non-breaking, additive):

| Requirement | Gap closed |
| :--- | :--- |
| API-002 AC1 | `GET /api/v1/incidents` now filters by `device_id`, `assignee`, `user`, and `from`/`to` time range; pagination aligned to `page`/`page_size` (matching `incident-query.schema.json` v0.1.1 and `incident-list-response.schema.json`). |
| API-002 AC3 | New `GET /api/v1/incidents/{incident_id}/audit` → `incident-audit-page.schema.json` (hash-chained history). |
| API-003 AC1 | `incident-update-request.schema.json` v0.2.0 adds `resolution`, `closure_reason`, `false_positive`, `reopen` (status/assignee/severity/note already present). |
| API-009 AC7 | New `POST /api/v1/detection-content/import` and `GET /api/v1/detection-content/{content_kind}/{content_id}/export` → `detection-content-bundle.schema.json`. |
| NTF-008 / API-005 AC4 | New `GET /api/v1/notifications` (incident filter, `catch_up`, cursor) → `notification-list-response.schema.json`; complements the existing WS catch-up frame. |

All `$ref`s in the OpenAPI document resolve (68 refs, 0 missing).

## 4. DTO drift (contract-side resolution)

Per the no-source-code constraint, the DTOs were not edited. Drift is captured in a machine-checkable map:

- `contracts/dto/dto-conformance.schema.json` — schema for the conformance map (validates with 0 errors).
- `contracts/dto/dto-conformance-map.json` — 13 schema↔DTO mappings and **22 documented drifts**, all `blocking: false`, all resolution `backend_align_to_contract`.

Drift classes found:

- `missing_required`: DTO defaults fields the contract requires (`wrapper_version`, `pipeline_context`, `signal_version`, `state_version`, `status`, `matched_signals`, `late_event_allowance_seconds`, `dlq_version`, `failed_at`, `error_message`, `envelope_version`, `published_at`, `content_type`).
- `missing_conditional`: EventTemplate mapping-match conditionals; PatternTemplate at-least-one-emission `anyOf`.
- `missing_validator`: CorrelationSignal `entity_context` minProperties 1.
- `looser_type` / `looser_constraint`: Gold `ocsf_event` untyped, `ocsf_version` not `const`, DetectionFinding `severity` unrestricted, window `group_values` unrestricted.
- `stricter_constraint`: MessagingEnvelope `producer` capped at 128 chars though the contract has no maximum.

These are implementation-entry tasks: the canonical schemas remain authoritative and the backend DTOs must be aligned during `/implement` (wire-validation paths must reject payloads the schemas reject). They do not block Gate 3.

## 5. Validation evidence (2026-11-28)

- Fixtures validated: **357**, mismatches: **0** (valid fixtures accepted, invalid fixtures rejected).
- Persistence manifest vs schema: **0 errors** (45 tables).
- DTO conformance map vs schema: **0 errors**.
- OpenAPI `$ref` resolution: **0 missing** (32 paths, 68 refs).
- `PROPOSED` contracts remaining: **0**.
- JSON parse check across `contracts/api`, `contracts/dto`, `contracts/persistence`: **0 errors**.

## 6. Implementation entry checklist

1. Author forward-only migrations in `db/migrations/` from the manifest; treat `0001_init.sql` as the projection baseline.
2. Align backend DTOs to `contracts/dto/dto-conformance-map.json` before wiring ingestion/API handlers.
3. Implement API routes against `contracts/api/openapi.json` (auth, incidents/audit, evidence, agents/devices, detection content import/export, notifications, WS).
4. Wire messaging against `contracts/messaging/messaging-envelope.schema.json` and `contracts/pipeline/dlq-envelope.schema.json`.
5. Run unit + integration validation (schema fixtures, E2E pipeline, DLQ/retry, cross-tenant isolation) before release gates.
