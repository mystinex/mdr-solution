# MDR Analyst Console UI & Backend API — Incremental Implementation Plan (Phase 1 MVP)

Status: APPROVED GATES - READY FOR IMPLEMENTATION (MVP)
Owners: `@frontend-engineer` (UI), `@backend-engineer` (API), `@mdr-contract` (client/interfaces)
Scope: Phase 1 Windows MVP analyst workflows: auth/RBAC, agent fleet visibility,
incident investigation/workflow, persistence, cross-tenant isolation.
Gates: Gate 1 (UI/API/IAM/INC), Gate 2 (`MDR_UI_Console_Architecture`,
`MDR_Console_API_Architecture`, `MDR_IAM_Tenancy_Architecture`,
`INC_Incident_Builder_Architecture`; ADR-0017/0018/0019/0021/0024/0025/0032/0033),
Gate 3 (`contracts/api/openapi.json`, `contracts/iam/*`, `contracts/pipeline/incident*`)
are APPROVED and locked.

This plan is written against the **approved** Gate 3 artifacts. H0 does not
re-author contracts; it generates the client and interfaces from them. Items in
§7 are explicitly out of scope.

## Execution Split (see `README.md`)

This plan is executed in two parts so it does not block notification/incident
APIs and so UI work can start before the full backend is live:

- **Part A — Foundation (H0-H2), early:** typed client + repository interfaces,
  auth/MFA/RBAC/session, WS ticket + real-time plumbing, fleet read. Unblocks
  Notification N9 and domain HTTP/WS wiring.
- **Part B — Experience (H3-H6), later:** incident read/evidence,
  workflow + retroactive-MITRE UI, live persistence wiring, E2E/security/accessibility.
- Frontend screens start against the OpenAPI mock server after H0; switch to live
  APIs as backend milestones land.
- **Endpoint ownership:** Console owns HTTP/WS endpoint wiring; domain plans
  (Incident, Notification, Risk) expose services. One endpoint per contract operation;
  do not duplicate domain repositories or DDL.

---

## 0. Cross-Cutting Rules (apply to every milestone)

- **Contract source of truth:** `contracts/api/openapi.json` (OpenAPI 3.1,
  `x-contract-status: APPROVED - PHASE 1 MVP`). Frontend consumes generated
  TypeScript types; backend consumes `contracts/api/*` and `contracts/iam/*`.
  Never hand-redefine a schema.
- **Canonical roles (exactly six):** `platform_admin`, `msp_admin`,
  `tenant_admin`, `soc_analyst`, `read_only_analyst`,
  `detection_content_admin` (`contracts/common/definitions.schema.json#/$defs/role`;
  ADR-0033). Deny-by-default; UI gating is defense-in-depth, server authoritative.
- **JWT claims:** `sub`, `tenant_id`, `roles[]`, `principal_type`, `scopes[]`,
  `delegation_id`, `session_epoch`, `iat`, `exp`, `jti`, `trace_id`
  (`contracts/iam/access-jwt-claims.schema.json`). No `allowed_tenant_ids[]`.
- **Tenant scoping:** one active tenant per session; `tenant_id` is derived only
  from verified claims and path/body tenant input is ignored (mismatch → 403 +
  audited). MSP/platform cross-tenant access uses a time-bounded
  `delegation_id` (delegation grants); switching tenants requires a
  tenant-scoped token (re-auth) per UI arch §7.
- **Auth MVP:** password login (`POST /auth/login` with `tenant_id`+email+password)
  + TOTP MFA for privileged roles (`/auth/mfa/verify`); SSO/identity federation
  is IAM-007 (Future) and out of MVP.
- **Mutations:** optimistic concurrency via `IfMatch` + `expected_updated_at`,
  idempotency via `IdempotencyKey` (`contracts/api/optimistic-concurrency`,
  `idempotency`; API-008, ADR-0018). Rate limits per user/tenant (API-007,
  ADR-0019; `contracts/api/rate-limit`).
- **Errors:** `contracts/api/error-envelope.schema.json` with `error_code`,
  `message`, `trace_id`; pagination via `contracts/api/pagination.schema.json`.
- **Untrusted telemetry:** XSS-safe rendering (escape text; DOMPurify only where
  HTML is unavoidable; ADR-0021, UI arch §9).
- **Audit:** mutations, authz failures, cross-tenant attempts, and tenant-context
  switches append to immutable audit stores (`mdr.identity_audit_log`,
  `mdr.incident_audit_log`); separate from operational telemetry.
- **Stack:** UI React 18 + Vite + React Router + TanStack Query + Zod + Tailwind/
  Radix; tests Vitest/RTL/Playwright. API FastAPI (ADR-0032) + async
  SQLAlchemy/asyncpg; Redis for sessions/WS fan-out/rate limits.

---

## 1. Implementation Milestones (`H0` – `H6`)

### H0 — Contract Foundation & Client Generation
**`@mdr-contract` / `@frontend-engineer` / `@backend-engineer`**
- Treat Gate 3 as locked: verify `contracts/api/openapi.json` covers the needed
  paths; do **not** regenerate schemas.
- Generate a typed TS client from `openapi.json` (e.g. `openapi-typescript`) into
  a shared package; wire Zod runtime validation of responses.
- Define backend repository **interfaces** (Protocols/ABCs) for users/sessions,
  delegation grants, agents/devices, incidents/evidence, audit — so mocks (H2–H4)
  and PostgreSQL (H5) are interchangeable.
- Add contract-fixture validation in CI (`contracts/fixtures/api/**`) and an
  OpenAPI mock server for UI development.
- **Acceptance:** generated client type-checks; repository interfaces defined;
  fixtures validate.
**Contracts:** `contracts/api/openapi.json`, `error-envelope`, `pagination`,
`rate-limit`, `idempotency`, `optimistic-concurrency`.
**Req:** API-006.

---

### H1 — Authentication, MFA, Session & RBAC
**Backend (`@backend-engineer`)**
- Implement `POST /auth/login`, `/auth/logout`, `/auth/refresh`,
  `/auth/mfa/verify`, `/auth/sessions/{session_id}/revoke`.
- Verify signature/expiry/`session_epoch`; enforce deny-by-default role + scope
  checks; derive `tenant_id` from claims only.
- MFA (TOTP + recovery codes) mandatory for privileged roles (ADR-0033).
- MSP: require active `delegation_id` matching the tenant (`contracts/iam/delegation-grant`);
  tenant switch issues a tenant-scoped token and records an audited context switch.
- Append `identity_audit_event` records for login success/failure, MFA, token
  revocation, authz denial, cross-tenant attempts.
**Frontend (`@frontend-engineer`)**
- Login + MFA screens; typed auth state; tenant re-auth/switch for MSP operators;
  route/control guards by role; clean 401/403/expired handling; in-memory/session
  token storage only (no sensitive localStorage).
- Zod-validate auth responses; surface `error-envelope.trace_id`.
**Tests:** valid/invalid/expired/tampered JWT, session-epoch revocation, MFA,
delegation mismatch → 403, cross-tenant denial, audit emission.
**Contracts:** `iam/access-jwt-claims`, `iam/auth-session`, `iam/auth-error`,
`iam/mfa-verification`, `iam/mfa-enrollment`, `iam/mfa-recovery-code`,
`iam/refresh-token-record`, `iam/delegation-grant`, `iam/identity-audit-event`,
`api/error-envelope`.
**Req:** IAM-003, IAM-004, IAM-005, IAM-006, IAM-008; UI-003; API-001.
**Acceptance:** Users/operators authenticate (with MFA where required) and access
only authorized tenants/sections; security events audited.

---

### H2 — Agent/Device Fleet Dashboard (Read) + Real-Time Push
**Backend**
- `GET /agents`, `GET /agents/{agent_id}`, `GET /devices`, `GET /devices/{device_id}`
  with pagination/filtering; tenant-scoped by claims.
- Real-time: `GET /ws/ticket` (single-use, 30 s TTL) + `GET /ws` subscription to
  `tenant:{tenant_id}:ws:agents`; durable catch-up via `console_notification_log`
  cursor (`console-ws-catchup`); `catchup_truncated` → client full refresh.
- Rate limiting per user/tenant (API-007).
- Dashboard summary is **derived client-side** from `/agents` + `/incidents`
  (no dedicated summary endpoint exists in the approved contract).
**Frontend**
- Fleet cards + searchable/filterable list; status badges, `os_type`
  (windows MVP; linux/macos seam), hostname/IP, agent version, policy version,
  UTC `last_seen`.
- Device profile detail drawer; loading/empty/error states.
- Shared real-time client (WS ticket → connect → cursor catch-up → polling
  fallback with backoff; visible live/reconnecting/polling indicator).
**Tests:** pagination/filtering, cross-tenant denial, WS ticket single-use,
catch-up replay, `catchup_truncated` fallback, polling fallback.
**Contracts:** `api/console-ws-ticket`, `console-ws-frame`, `console-ws-catchup`,
`api/pagination`, `api/rate-limit`, `agent/device-profile` (read model),
`persistence` (inventory tables).
**Req:** UI-001, API-004, API-005, API-007; BKD-006/BKD-010 (health surfaces).
**Acceptance:** Dashboard shows accurate tenant-scoped connectivity/profile and
updates live with reliable catch-up/fallback.

---

### H3 — Incident Read & Evidence Inspector
**Backend**
- `GET /incidents` (filter by severity, classification, status, device, time),
  `GET /incidents/{incident_id}`, `GET /incidents/{incident_id}/evidence`,
  `GET /incidents/{incident_id}/audit`.
- Join incident → agent/device + Gold OCSF evidence + detection findings + RAG
  enrichment; redact per ADR-0021 before returning evidence.
- Tenant-scoped; rate limited.
**Frontend**
- Paginated triage queue: severity, `classification_category`
  (`mitre_attack`/`policy_violation`/`health`/`operational`/`anomaly`),
  deterministic `risk_score`, status, device/agent, UTC timestamps.
- Detail view: agent/device context; chronological evidence timeline + Gold OCSF
  inspector with strict XSS-safe escaping (`cmd_line`, paths, registry);
  risk factor breakdown; **distinct** `detection_confidence` vs
  `mitre_mapping_confidence`; MITRE enrichment panel separating
  `confirmed_observations`/`evidence_supported_interpretations`/`hypotheses`/
  `missing_evidence` (non-blocking; show `enrichment_status` when unavailable).
- Real-time incident list/detail updates via the H2 WS client.
**Tests:** query filters, tenant isolation, evidence redaction, XSS payload
rendering, enrichment-unavailable state, pagination edges.
**Contracts:** `api/incident-query`, `incident-list-response`, `incident-audit-page`,
`pipeline/incident`, `pipeline/detection-finding`, `gold/gold-envelope`,
`pipeline/rag/rag-output-envelope`.
**Req:** UI-002, API-002; INC; MIT-004 (non-blocking display).
**Acceptance:** Authorized users browse/inspect incidents with correct evidence,
confidence separation, and safe rendering.

---

### H4 — Incident Workflow Actions (Mutations)
**Backend**
- `PATCH /incidents/{incident_id}` using `incident-update-request`: status,
  assignee, severity, note, resolution, closure_reason, false_positive, reopen.
- Enforce valid status transitions; optimistic concurrency (`IfMatch` /
  `expected_updated_at`), idempotency (`IdempotencyKey`); append
  `mdr.incident_audit_log`; scope by role (`soc_analyst`+ may act, read-only may not).
**Frontend**
- Workflow controls with confirmation, optimistic UI + React Query invalidation,
  conflict (409/If-Match) and idempotent-retry handling, audit trail view.
**Tests:** valid/invalid transitions, concurrency conflict, idempotent replay,
RBAC (read-only denied), audit append.
**Contracts:** `api/incident-update-request`, `optimistic-concurrency`,
`idempotency`, `pipeline/incident`.
**Req:** UI-007, API-003, API-008.
**Acceptance:** Authorized users perform audited lifecycle actions safely under
concurrency and retries.

**Retroactive MITRE technique tagging (INC-009) — UNBLOCKED (Gate 3 approved, OpenAPI 0.3.0).**
- **Backend:** `POST /api/v1/incidents/{incident_id}/mitre-attributions` using
  `retroactive-mitre-attribution-request`; validate `technique_ids` (ATT&CK IDs),
  `rationale`, and `expected_updated_at`; enforce `If-Match` + `Idempotency-Key`;
  add confirmed techniques additively, preserve the original automated
  `classification_category` in history, set `new_classification = mitre_attack`,
  and append an immutable `retroactive_mitre_tag` `incident-audit-log` entry.
  Return `retroactive-mitre-attribution-response` (`{ attribution, incident, audit_entry }`).
- **Frontend:** technique-tagging control in the MITRE panel (ATT&CK multi-select +
  rationale + confirm); render confirmed tags distinctly from
  `rag_suggested_techniques`; optimistic update with conflict/retry handling.
- **Tests:** valid tagging, malformed technique IDs, idempotent replay, If-Match
  conflict, RBAC (read-only denied), audit entry + original-classification preservation.
- **Contracts:** `api/retroactive-mitre-attribution-request`,
  `api/retroactive-mitre-attribution-response`,
  `pipeline/retroactive-mitre-attribution`, `pipeline/incident-audit-log`,
  `optimistic-concurrency`, `idempotency`.
- **Req:** INC-009, UI-007, API-003, API-008.
- **Acceptance:** Analysts attach confirmed ATT&CK techniques with immutable audit
  and preserved original classification, safely under concurrency and retries.

---

### H5 — Persistence Integration (parallelizable after H0)
**Backend & DB**
- **Do not author duplicate DDL.** Apply the existing
  `db/migrations/0001_init.sql`, which already defines: `mdr.tenants`,
  `mdr.users`, `mdr.user_sessions`, `mdr.delegation_grants`,
  `mdr.identity_audit_log`, `mdr.agents`, `mdr.devices`, `mdr.gold_events`,
  `mdr.detection_findings`, `mdr.incidents`, `mdr.incident_findings`,
  `mdr.incident_timeline`, `mdr.incident_audit_log`, `mdr.console_notification_log`.
  Add a new migration only for genuinely missing columns/tables.
- Implement async PostgreSQL repositories (SQLAlchemy/asyncpg) with strictly
  parameterized queries and leading `tenant_id` composite indexes.
- Create deterministic seed scripts in `db/seeds/`: multi-tenant users across the
  six roles, MSP delegation grants, Windows agents/devices, Gold events,
  detection findings, incidents (no plaintext secrets; deterministic IDs).
- Swap mock repositories for live repositories without changing contracts.
**Tests:** repository unit + DB integration, tenant-isolation query tests, seed
determinism.
**Contracts:** `persistence/postgres-schema`, `persistence/redis-key-layout`,
domain schemas above.
**Req:** API-001 (isolation), BKD (inventory); DAT/IAM audit.
**Acceptance:** UI reads/updates live PostgreSQL-backed data end-to-end.

---

### H6 — End-to-End, Security & Cross-Tenant Validation
**`@integration-test-engineer` / `@unit-test-engineer`**
- Cross-tenant isolation: Tenant A cannot list/read/mutate Tenant B agents or
  incidents (403, no existence leak, audited).
- MSP delegation: authorized tenants allowed; unauthorized → 403; expired/revoked
  delegation → 401/403; tenant switch re-auth audit.
- Auth matrix: login failure, MFA, expired/tampered JWT, session-epoch revocation,
  RBAC boundaries per role.
- Contract fixtures validated; error envelope `trace_id`; pagination edge cases;
  empty states.
- Frontend: XSS-safe rendering of malicious `cmd_line`/paths/registry; live→
  reconnect→polling transitions; accessibility checks (UI arch §13).
- Data consistency across PostgreSQL ↔ API ↔ UI (timestamps, severity, risk,
  confidence separation, agent association, audit).
**Acceptance:** All auth, fleet, incident read/workflow, and isolation workflows
pass functional, security, and contract tests.

---

## 2. Summary Dependency Flow

```text
H0 (Contract client + repository interfaces)
 ├──► H1 (Auth + MFA + RBAC + delegation)
 │      └──► H2 (Fleet read + WS real-time/catch-up)
 │             └──► H3 (Incident read + evidence + enrichment)
 │                    └──► H4 (Incident workflow actions)
 │                           └──► H6 (E2E + security + isolation)
 └──► H5 (Persistence + seeds; parallelizable after H0) ──► H6
```

---

## 3. Contract → Milestone Map

| Contract | Milestone(s) |
|---|---|
| `contracts/api/openapi.json` | H0–H6 |
| `contracts/api/error-envelope`, `pagination`, `rate-limit`, `idempotency`, `optimistic-concurrency` | H0–H4 |
| `contracts/iam/access-jwt-claims`, `auth-session`, `auth-error`, `mfa-*`, `refresh-token-record` | H1 |
| `contracts/iam/delegation-grant`, `identity-audit-event`, `role-permission-matrix` | H1, H5 |
| `contracts/api/console-ws-ticket`, `console-ws-frame`, `console-ws-catchup` | H2, H3 |
| `contracts/api/incident-query`, `incident-list-response`, `incident-audit-page` | H3 |
| `contracts/api/incident-update-request` | H4 |
| `contracts/pipeline/incident`, `detection-finding`, `gold/gold-envelope`, `rag/rag-output-envelope` | H3 |
| `contracts/api/retroactive-mitre-attribution-request`, `contracts/api/retroactive-mitre-attribution-response`, `contracts/pipeline/retroactive-mitre-attribution`, `contracts/pipeline/incident-audit-log` | H4 |
| `contracts/persistence/postgres-schema`, `redis-key-layout` | H5 |

---

## 4. Requirement Traceability Matrix

| Milestone | Requirement IDs | Key AC focus | Contracts |
|---|---|---|---|
| H0 | API-006 | Contract-first typing/versioning/errors | `openapi.json` |
| H1 | IAM-003/004/005/006/008; UI-003; API-001 | Auth+MFA, roles/scopes, delegation, audit | `iam/*` |
| H2 | UI-001; API-004/005/007 | Fleet read, WS catch-up, quotas | `console-ws-*`, `pagination` |
| H3 | UI-002; API-002 | Incident read, evidence redaction, confidence separation | `incident-query`, `pipeline/*` |
| H4 | UI-007; API-003/008 | Lifecycle actions, concurrency, idempotency, audit | `incident-update-request` |
| H5 | API-001; DAT/IAM audit | Live persistence, tenant-scoped queries, seeds | `persistence/*` |
| H6 | UI-001/002/003/007; API-001..008 | Isolation, security, contract fidelity | all |

Definition of Done (every milestone): consumes listed contracts (no re-derived
schemas); lint/type-check/build clean; structured logs with
`tenant_id`/`trace_id`; no secrets in logs/UI storage; unit + integration + (UI)
component tests; audit on mutations/authz failures.

---

## 5. Test Strategy

- **Contract:** OpenAPI fixture validation in CI; generated client compiles; Zod
  response validation rejects drift.
- **Backend unit/integration:** auth matrix, RBAC per six roles, delegation,
  tenant-isolation queries, incident transitions, concurrency/idempotency,
  rate limiting, evidence redaction.
- **Frontend:** Vitest/RTL component tests (guards, states, safe rendering);
  Playwright E2E (login, fleet, incident read/workflow, live/polling fallback,
  accessibility).
- **Security:** XSS payloads, tampered/expired JWT, cross-tenant IDOR attempts,
  operator-without-delegation, read-only mutation denial.

---

## 6. Dependencies & Prerequisites

- `db/migrations/0001_init.sql` applied (schema already exists).
- Redis: session store, WS pub/sub, rate limiting (ADR-0019/0025).
- IAM provisioning: role catalogue, users, delegation grants, MFA factors.
- Upstream Gold events/detection findings for evidence; RAG enrichment
  (non-blocking) for the MITRE panel.
- OpenAPI→TS generator + mock server; CI schema validator.
- TLS endpoint for REST + WSS; single-use WS ticket service.

---

## 7. Deferred / Out of Scope for This Plan

- **SSO / identity federation** — IAM-007 (Future).
- **Detection content admin UI/API (UI-006/API-009), notification preferences
  (UI-008), admin tenant/user/role management (UI-004)** — separate console
  milestone; contracts exist but are not covered here.
- **Notification delivery** (NTF component) beyond consuming incident push frames.
- Multi-OS (linux/macos) fleet views beyond the `os_type` seam.
