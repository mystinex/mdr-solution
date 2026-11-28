# MDR Console (Platform) API Architecture

Version: 1.1
Status: APPROVED - ALL PHASES
Gate 2 Approval: 2026-11-26
Scope: Phase 1 Windows MVP Console/Platform API, with Phase 2+ scale-out and
multi-consumer seams.
Gate 1 Reference: `docs/requirements/components/API_Console_API_Requirements.md`
(`API-001` to `API-009`), approved `APPROVED - ALL PHASES` on 2026-11-18; related
`BKD-004`, `BKD-006`, `BKD-008`, `BKD-011`, `IAM-002`, `IAM-003`, `IAM-004`,
`IAM-005`, `IAM-006`, `IAM-008`, `INC-*`, `DET-004`, `NTF-*`, `MIT-*`, `DAT-004`,
`DAT-007`, `SEC-006`, `OBS-001` and the approved role catalogue in
`docs/requirements/MDR_Glossary.md`.
Related: `docs/architecture/MDR_End_to_End_Architecture.md`,
`docs/architecture/MDR_Backend_Gateway_Architecture.md`,
`docs/architecture/MDR_UI_Console_Architecture.md`,
`docs/architecture/MDR_IAM_Tenancy_Architecture.md`,
`docs/architecture/MDR_Data_Lifecycle_Architecture.md`,
`docs/adr/ADR-0008`, `ADR-0010`, `ADR-0011`, `ADR-0012`.

## 1. Purpose and Audience

This document defines the authenticated, tenant-scoped Console (Platform) API
surface: the REST and WebSocket interface through which the Analyst/Admin
Console and authorized integrations read incidents, agents and detection
content, perform permitted lifecycle actions, and receive real-time state
changes. It fixes API boundaries, the request pipeline, versioning and error
conventions, idempotency, rate limiting, real-time push and catch-up, and the
security/audit seams. Concrete endpoint schemas, OpenAPI documents, JSON
schemas and WebSocket frames are owned by `@mdr-contract`; this document fixes
the architecture those contracts must satisfy.

Audience: `@mdr-architect`, `@mdr-contract`, `@backend-engineer`,
`@frontend-engineer`, `@unit-test-engineer`, `@integration-test-engineer`,
`@cicd-engineer`.

## 2. Holistic Scope and Phased Boundaries

### 2.1 Phase 1 (Windows MVP)

- Every business request is authenticated, authorized and scoped to the
  caller's tenant, with `tenant_id` derived from the verified identity and never
  from client-supplied tenant input (`API-001`).
- Incident read API: list with filtering (status, severity, risk, device, user,
  time range), sort and pagination; detail with contributing findings, evidence
  references, risk score and explanation, MITRE context, enrichment status and
  audit history; UTC timestamps and stable identifiers (`API-002`).
- Incident update API: status, assignment, notes, resolution, closure reason,
  false-positive determination and reopen; server-side status-transition
  validation; idempotent retry and conflict detection; audit history (`API-003`,
  `API-008`).
- Agent and device API: read-only roster, connectivity status, last-seen,
  health and active policy version within tenant scope (`API-004`). Operational
  action requests are explicitly Future.
- Real-time state API: authenticated, tenant-scoped WebSocket push for incident
  and agent state changes with durable catch-up on reconnect (`API-005`,
  `ADR-0008`).
- Contract, versioning and error handling: explicit API version, additive
  compatibility, versioned deprecation for breaking changes, stable error
  code/message/trace id, consistent pagination/filtering/sorting, and a
  machine-readable specification maintained as part of the contract
  (`API-006`).
- Rate limiting and tenant quotas: configurable per-user and per-tenant limits
  with explicit rate-limit responses and observable enforcement (`API-007`).
- Detection content API: list identifiers/versions/lifecycle status, validate
  before activation, activate/rollback under an authorized role, tenant-scoped
  unless explicitly shared, and reject invalid content with a reason
  (`API-009`).
- Strict tenant isolation, hostile-input handling and immutable audit for
  security/access events (`API-001`, `IAM-008`, `DAT-007`).

### 2.2 Phase 2+ (Future)

- Horizontal scale-out behind a load balancer or API gateway, with stateless
  HTTP replicas and scalable WebSocket fan-out.
- Agent operational actions (health check, diagnostics, policy refresh, status
  request) with unique request identifiers and tracked outcomes (`API-004`,
  `BKD-011`).
- Full detection-content authoring/editing in addition to view/validate/
  activate/rollback.
- Enterprise SSO/SCIM for API consumer identity, custom per-tenant roles and
  fine-grained scopes (`IAM-007`).
- Additional machine consumers and integration surfaces with the same versioning,
  idempotency and isolation guarantees.
- Managed pub/sub or dedicated real-time gateway replacing in-process WebSocket
  fan-out.

### 2.3 Seams Preserved

- The API sits behind a transport-agnostic routing layer; REST/WebSocket can be
  fronted by an external gateway without changing domain contracts.
- Domain services (incident, agent/device, detection content, notification, IAM)
  are reached through typed clients so their internal evolution is contained.
- Real-time transport is behind an interface; WebSocket can be supplemented or
  replaced by SSE/managed pub/sub without changing notification payloads
  (`ADR-0008`).
- `tenant_id`-leading keys and application-level scoping remain valid when
  PostgreSQL RLS is added in Phase 2+ (`ADR-0011`).
- Contract-first OpenAPI/JSON schema in `contracts/` remains the single source of
  truth; generated server and client models are never hand-edited.

## 3. System Context and External Boundaries

```mermaid
flowchart LR
  subgraph Clients["Clients"]
    SPA["Analyst / Admin Console<br/>React + TypeScript"]
    INT["Authorized Integrations<br/>(future machine consumers)"]
  end
  API["Console API<br/>REST + WebSocket"]
  AUTH["IAM / Auth Service<br/>login, MFA, tokens, RBAC"]
  INC["Incident Service<br/>(findings, evidence, risk, MITRE)"]
  AGT["Agent / Device Service<br/>(roster, health, policy version)"]
  DET["Detection Content Service"]
  NTF["Notification Service"]
  RAG["MITRE RAG<br/>(non-blocking enrichment)"]
  BUS[("Event Bus<br/>Redis Streams")]
  PG[("PostgreSQL<br/>Gold SoR, audit, log")]
  REDIS[("Redis<br/>sessions, rate limits, cache, pub/sub")]
  BLOB[("Blob archive<br/>Bronze/Silver refs")]
  TEAMS["Microsoft Teams<br/>(external)"]
  LLM["LLM Provider<br/>(external)"]

  SPA -->|"REST/JSON over HTTPS"| API
  SPA <-->|"WSS push + catch-up"| API
  INT -->|"REST/JSON over HTTPS"| API
  API -->|"tokens, RBAC, tenant registry"| AUTH
  API --> INC
  API --> AGT
  API --> DET
  API --> NTF
  INC --> RAG
  RAG --> LLM
  NTF --> TEAMS
  INC --> PG
  AGT --> PG
  DET --> PG
  API --> REDIS
  API --> PG
  INC --> BUS
  INC --> BLOB
```

External boundaries:

- **Analyst/Admin Console and authorized integrations:** the only clients of
  the Console API; never trusted for tenant or role claims.
- **IAM/Auth service:** login, MFA, token issuance/refresh/revocation, RBAC,
  tenant registry, MSP delegation and agent enrollment. The Console API exposes
  the authenticated HTTP surface but delegates identity decisions to IAM.
- **Incident service:** incident lists/details, contributing findings, evidence
  references, risk score/explanation, MITRE context, enrichment status and
  investigation/audit history.
- **Agent/Device service:** agent roster, connectivity status, last-seen, health,
  device profiles and active policy version.
- **Detection Content service:** content identifiers, versions, lifecycle status,
  validation results and activation/rollback.
- **Notification service:** delivery status and preference management.
- **MITRE RAG:** optional, non-blocking enrichment context; its availability never
  blocks API reads or incident processing.
- **Data plane:** PostgreSQL (Gold system of record, audit, notification log),
  Redis (sessions, rate limits, hot cache, live pub/sub fan-out) and blob archive
  (provenance references). Internal; never exposed to clients.
- **External providers:** Microsoft Teams (notification delivery, backend-owned)
  and the LLM provider (RAG, behind a provider interface). The Console API never
  calls them directly.

## 4. Component Catalog and Boundaries

| Component | Responsibility | Must not own |
| :--- | :--- | :--- |
| HTTP/REST Router | Route registration, request parsing, response shaping, OpenAPI serving. | Authorization decisions, business rules |
| Auth Middleware | Verify JWT signature/expiry/epoch, extract claims, establish request context. | Password storage, MFA logic |
| Authorization/Tenant Guard | Deny-by-default RBAC and `tenant_id` match; reject cross-tenant access. | Granting permissions, role catalog ownership |
| Rate Limiter | Layered per-user and per-tenant limits; 429 responses with retry guidance. | Quota policy authoring |
| Idempotency/Concurrency Guard | Replay protection and optimistic-concurrency checks for mutations. | Incident state-machine logic |
| Incident Resource Handlers | Read/write incident views and workflow actions via Incident service. | Detection, correlation, scoring, incident building |
| Agent/Device Resource Handlers | Read-only roster, status, health, policy version. | Endpoint control, telemetry ingestion |
| Detection Content Handlers | List, validate, import/export bundles, activate, roll back via Detection Content service. | Evaluating detection rules |
| Admin Resource Handlers | Tenants, users/roles, delegations, audit read, notification preferences via IAM/Notification services. | Cross-tenant access without authorization |
| Evidence Shaper / Redactor | Paginate evidence and apply DAT-004 redaction/masking before return. | Storing or mutating Gold events |
| WebSocket Gateway | Ticket exchange, tenant-scoped subscriptions, live push, catch-up cursor. | Business rule evaluation, endpoint telemetry |
| Error/Trace Middleware | Stable error envelope and `trace_id`; never leak internals or secrets. | Audit persistence |
| Audit Client | Emit immutable identity/access and mutation audit records. | Durable audit storage implementation |
| Downstream Service Clients | Typed, timeout-bounded, circuit-broken calls to domain services. | Domain service internals |
| Health/Ops | `/healthz`, `/readyz`, `/metrics`. | Durable audit |

The Console API must never implement detection, correlation, scoring, incident
building or RAG; it presents backend results and submits permitted actions.

## 5. High-Level Design (HLD)

### 5.1 Request pipeline (authentication, authorization, tenant scoping)

```mermaid
sequenceDiagram
  participant C as Client
  participant API as Console API
  participant IAM as IAM/Auth
  participant RL as Rate Limiter
  participant SVC as Domain Service
  participant AUD as Audit Store

  C->>API: HTTPS request + access JWT
  API->>API: verify signature, exp, session_epoch
  API->>IAM: resolve roles, scopes, delegation (cached)
  API->>API: derive tenant_id; reject claim/resource mismatch
  API->>RL: check per-user then per-tenant limit
  alt limit exceeded
    RL-->>C: 429 + Retry-After
  end
  API->>API: deny-by-default RBAC check
  alt denied
    API->>AUD: authz_denied (tenant-scoped)
    API-->>C: 403
  end
  API->>SVC: tenant-scoped domain call
  SVC-->>API: result
  opt mutation or security event
    API->>AUD: append immutable audit record
  end
  API-->>C: response + trace_id
```

- Middleware order: request/trace id -> authentication -> tenant/RBAC ->
  rate limiting -> idempotency -> handler. Rate limiting runs after
  authentication so per-user and per-tenant identity are known.
- `tenant_id` is derived only from verified claims; any path/body tenant input is
  ignored and a mismatch is rejected and recorded (`API-001`).
- Cross-tenant attempts return 403 without leaking resource existence and are
  audited.

### 5.2 Incident read

```mermaid
sequenceDiagram
  participant C as Client
  participant API as Console API
  participant INC as Incident Service
  participant RAG as MITRE RAG

  C->>API: GET /api/v1/incidents?filters&sort&cursor
  API->>INC: tenant-scoped list query
  INC-->>API: page + next cursor
  API-->>C: incident summary page
  C->>API: GET /api/v1/incidents/{id}
  API->>INC: incident detail (findings, evidence refs, risk)
  INC->>RAG: fetch cached enrichment (if available)
  RAG-->>INC: context or unavailable
  INC-->>API: detail + enrichment_status
  API-->>C: detail (risk, confidence, MITRE kept distinct)
```

- Detail includes contributing findings, evidence references, risk score and
  explanation, MITRE context, enrichment status, `classification_category`,
  automated `rag_suggested_techniques[]`, analyst-confirmed
  `confirmed_mitre_techniques[]` and audit history (`API-002`, `INC-009`).
- Detection confidence, MITRE mapping confidence and risk score are returned as
  distinct fields; the API never implies equivalence.
- Enrichment unavailability is reported as an explicit status; reads never block
  on RAG.
- All timestamps are UTC; identifiers are stable and reusable.

### 5.3 Incident update (idempotency and optimistic concurrency)

```mermaid
sequenceDiagram
  participant C as Client
  participant API as Console API
  participant IDEM as Idempotency Guard
  participant INC as Incident Service
  participant AUD as Audit Store

  C->>API: PATCH incident + Idempotency-Key + expected_version
  API->>API: authorize role
  API->>IDEM: lookup key (tenant-scoped)
  alt key seen
    IDEM-->>C: replay stored outcome
  else new key
    API->>IDEM: reserve key (SET NX EX)
    API->>INC: validate transition + update WHERE version = expected
    alt version mismatch
      INC-->>API: conflict
      API->>IDEM: release reservation
      API-->>C: 409 with current version
    else success
      INC->>AUD: incident audit entry
      API->>IDEM: store outcome (24h)
      API-->>C: updated incident
    end
  end
```

- Mutating requests accept a caller-supplied idempotency key; a retry returns the
  original outcome without repeating the side effect (`API-008`).
- Concurrent updates are detected by optimistic concurrency (`version` +
  `expected_version`/`If-Match`) and reported as 409, never silently overwritten.
- Status transitions are validated server-side; invalid transitions are rejected
  (`API-003`).
- Every accepted update is recorded in the incident audit history.

### 5.4 Agent/device read and real-time push with catch-up

```mermaid
sequenceDiagram
  participant C as Client
  participant API as Console API
  participant AGT as Agent/Device Service
  participant WS as WebSocket Gateway
  participant LOG as Notification Log
  participant PUB as Redis Pub/Sub

  C->>API: GET /api/v1/agents
  API->>AGT: tenant-scoped roster + health
  AGT-->>API: agents (status, last_seen, policy_version)
  API-->>C: page
  C->>API: POST /api/v1/ws/ticket
  API-->>C: single-use ticket (30s)
  C->>WS: WSS connect with ticket + last cursor
  WS->>LOG: read notifications after cursor
  LOG-->>WS: missed frames (bounded)
  WS-->>C: catch-up frames or catchup_truncated
  WS->>PUB: subscribe tenant channel
  PUB-->>WS: live incident/agent frames
  WS-->>C: live frames
```

- New/updated incidents are pushed within 2 s p95; agent connectivity/health
  changes within 10 s p95 (`API-005`).
- Frames are lightweight notifications; the client fetches full detail over REST
  and reconciles by resource id and cursor.
- Catch-up uses a durable, per-tenant notification log with a monotonic cursor;
  if the cursor is older than retention, the gateway signals `catchup_truncated`
  and the client performs a full REST refresh.
- Live fan-out uses Redis Pub/Sub; each replica subscribes only to the tenant
  channels of its connected sessions. Push failure never blocks incident or agent
  processing (`API-005` AC5).

### 5.5 Detection content validation, activation and rollback

```mermaid
sequenceDiagram
  participant C as Client
  participant API as Console API
  participant DET as Detection Content Service
  participant AUD as Audit Store

  C->>API: POST /detection-content/{id}/validate
  API->>DET: validate candidate version
  DET-->>API: valid | invalid(reason)
  API-->>C: validation result
  C->>API: POST /detection-content/{id}/activate
  API->>API: require Detection-Content Admin role
  API->>DET: activate version for tenant (or platform default)
  DET->>AUD: content_activated
  DET-->>API: active_version
  API-->>C: activation result
  C->>API: POST /detection-content/{id}/rollback
  API->>DET: roll back to previous approved version
  DET->>AUD: content_rolled_back
  API-->>C: rollback result
```

- Validation precedes activation; invalid content is rejected with a reason
  (`API-009`).
- Activation and rollback require the Detection-Content Administrator role and
  are audited (`API-009` AC3, `IAM-008`).
- Changes affect only the authorized tenant unless content is explicitly
  platform-scoped (§9).
- Content activation behavior is defined by `DET-004`.

### 5.6 Failure, retry, timeout and DLQ handling

- **Downstream calls:** timeout-bounded (per-operation budgets, e.g., 2 s reads,
  5 s writes) with circuit breakers. GETs may be retried with exponential backoff
  and jitter; mutations are retried only when they carry an idempotency key.
- **Idempotency store unavailable:** fall back to the database unique constraint;
  if neither is available, reject the mutation (fail closed) rather than risk a
  duplicate side effect.
- **Rate-limit store unavailable:** degrade to a per-replica in-memory limit to
  preserve availability without permitting unbounded abuse; alert operators.
- **Audit store unavailable:** security-sensitive mutations fail closed; audit
  events are durably buffered and retried, and the outage is alerted
  (`IAM-008`, `DAT-007`).
- **Real-time push failure:** frames remain in the notification log; clients
  catch up on reconnect or fall back to REST polling with backoff. Push failure
  never blocks processing (`API-005` AC5).
- **Async side effects:** published through a transactional outbox; failed
  consumers retry with backoff and route permanent failures to `<stream>.dlq`
  with failure metadata for audited, admin-triggered replay.
- **Enrichment unavailability:** MITRE context is reported as unavailable; reads
  and incident processing continue.

## 6. API Surface and Conventions

### 6.1 Resource groups (indicative; final paths owned by `@mdr-contract`)

| Resource group | Path prefix | Methods | Requirement |
| :--- | :--- | :--- | :--- |
| Auth/session | `/api/v1/auth` | login, MFA, refresh, logout, session revoke | `API-001`, `IAM-003`, `IAM-006` |
| Incidents | `/api/v1/incidents` | list, detail, update/action | `API-002`, `API-003`, `API-008` |
| Incident evidence | `/api/v1/incidents/{id}/evidence` | paginated read | `API-002` |
| Agents/devices | `/api/v1/agents`, `/api/v1/devices` | list, detail | `API-004` |
| Agent actions (Future) | `/api/v1/agents/{id}/actions` | request, status | `API-004`, `BKD-011` |
| Detection content | `/api/v1/detection-content` | list, validate, import, export, activate, rollback | `API-009`, `DET-004` |
| Admin | `/api/v1/admin/*` | tenants, users/roles, delegations, audit, notifications | `API-001`, `IAM-004`, `IAM-005`, `NTF-*` |
| Real-time | `/api/v1/ws/ticket`, `/api/v1/ws` | ticket, WebSocket | `API-005`, `ADR-0008` |
| Operations | `/healthz`, `/readyz`, `/metrics`, `/openapi.json` | probes, spec | `API-006`, `OBS-*` |

### 6.2 Versioning, pagination, filtering and sorting

- URL path versioning (`/api/v1`); each API exposes an explicit version
  (`API-006` AC1).
- Additive changes are non-breaking; breaking changes require a new version and
  a documented deprecation period (`API-006` AC2/3).
- Cursor-based pagination with a stable, opaque cursor; bounded default and
  maximum page sizes. Filtering and sorting follow consistent conventions across
  endpoints (`API-006` AC5).
- All timestamps are UTC ISO-8601 (`API-006` AC7).
- The machine-readable specification (OpenAPI 3.1) is authored in `contracts/` and
  served at `/openapi.json`; it is the source of truth (`API-006` AC6).

### 6.3 Error model

- Every error returns a stable machine `code`, a human-readable `message`, a
  `trace_id` and optional field-level `details` (`API-006` AC4).
- HTTP status mapping: 400 validation, 401 unauthenticated/expired, 403
  unauthorized/cross-tenant, 404 not found (tenant-scoped), 409 conflict,
  429 rate limited, 5xx server/dependency failure.
- Errors never expose stack traces, secrets, tokens or cross-tenant existence.

### 6.4 Idempotency and concurrency

- Mutating requests accept an `Idempotency-Key` header; keys are scoped to
  `{tenant_id}` and the operation.
- The idempotency guard uses Redis `SET NX EX` (24 h TTL) with a database unique
  constraint as a backstop; a replay returns the stored outcome.
- Optimistic concurrency uses an incident `version` integer with
  `expected_version` (or `If-Match`); mismatches return 409 with the current
  version.
- Idempotency and conflict outcomes are recorded in the audit trail
  (`API-008`).

### 6.5 Rate limiting and tenant quotas

- Two layers: per-user (default 600 requests/minute) and per-tenant (default
  6,000 requests/minute), configurable per tenant and per user/service identity
  (`API-007`).
- Redis sliding-window counters; on exhaustion return 429 with `Retry-After` and
  `X-RateLimit-*` guidance (`API-007` AC2).
- Enforcement is tenant-isolated: one tenant's traffic never degrades another
  tenant's availability (`API-007` AC4).
- Quota and limit events are emitted to observability and administrators
  (`API-007` AC3).

## 7. Real-Time Push and Catch-Up

- Authenticate the WebSocket handshake with a REST-issued, single-use ticket
  (30 s TTL); never place long-lived tokens in URLs or logs (`ADR-0008`).
- Bind each socket to the verified `tenant_id`, roles and scopes; subscribe only
  to tenant-scoped channels (`tenant:{tenant_id}:ws:incidents`,
  `tenant:{tenant_id}:ws:agents`).
- Frame shape (contract-owned): `event_type`, `tenant_id`, `resource_id`,
  `severity`, `occurred_at`, `cursor`, `trace_id`; no full payloads.
- Durable catch-up: notification frames are appended to a per-tenant
  `console_notification_log` table with a monotonic `cursor`; the gateway replays
  frames after the client's last cursor, bounded by retention.
- If the cursor predates retention, return `catchup_truncated` so the client
  performs a full REST refresh instead of assuming gap-free delivery.
- Live fan-out uses Redis Pub/Sub per tenant; replicas subscribe to channels for
  their connected sessions. Heartbeat ping/pong and idle timeouts apply.
- Per-user concurrent connection caps (e.g., 5) and per-tenant caps protect
  capacity.
- Polling fallback with backoff when WebSocket is unavailable; a visible
  connection-state indicator distinguishes live, reconnecting and polling.

## 8. Authentication, Authorization, Tenant Scoping and Audit

- Access JWT (15 min) + opaque rotating refresh token issued by IAM; the API
  verifies signature, expiry and session epoch on every request (`IAM-006`).
- JWT claims consumed: `sub`, `tenant_id`, `roles`, `scopes`, `delegation_id`,
  `session_epoch`, `iat`, `exp`, `jti`, `trace_id`.
- Canonical roles drive deny-by-default permission checks; the server is
  authoritative and UI gating is defense in depth (`IAM-004`).
- Platform-level administrative access requires an explicitly granted scope
  (`scopes` claim) in addition to the role; access to a tenant remains
  enumerated (`API-001` AC5, `IAM-004` AC8).
- MSP access requires an active, time-bounded, unexpired `delegation_id` scoped to
  the same tenant; delegated actions record the delegation basis (`IAM-005`).
- Expired or revoked credentials are rejected; permission changes and
  deactivation increment the session epoch and revoke refresh tokens
  (`IAM-006`).
- Audit: all mutations, authorization failures and cross-tenant attempts are
  appended to the immutable audit store; routine reads are not audited except
  audit-store access (`IAM-008`, `DAT-007`).
- Audit records are tenant-scoped and separate from operational telemetry.

## 9. Detection Content Tenancy and Activation

- Content items carry an explicit `scope`:
  - `platform`: shared, versioned content managed by platform/detection content
    administrators.
  - `tenant`: tenant-specific overrides or additions.
- Each tenant holds an `active_version` pointer per content item, with a
  platform default fallback. Activation and rollback change the pointer, so the
  blast radius is bounded to the intended tenant (or platform default) and never
  silently affects other tenants (`API-009` AC5).
- Validation is mandatory before activation; invalid content is rejected with a
  reason (`API-009` AC2/6).
- Activation/rollback require the Detection-Content Administrator role and are
  audited (`API-009` AC3).
- Content changes never alter detection, correlation or scoring logic in the API;
  the API only drives content lifecycle through the Detection Content service.

## 10. Evidence Access and Redaction

- Incident evidence is exposed through a dedicated paginated endpoint; evidence
  references point to Gold events and provenance refs (`API-002`).
- Raw telemetry (command lines, paths, registry values, scripts, hostnames,
  usernames) is treated as hostile input (`SEC-006`).
- The API returns structured values (never HTML); the frontend escapes them for
  display.
- Sensitive fields are redacted or masked server-side per `DAT-004` before
  return. A field-level `redacted` indicator is included. Unmasking requires a
  permitted role and is audited.
- Access to raw Gold events is permission-gated and paginated; the API does not
  expose Bronze/Silver blobs directly.

## 11. Persistence and State

- **PostgreSQL:** Gold system of record read-through via domain services; the
  Console API stores idempotency backstop rows, the per-tenant
  `console_notification_log` (durable catch-up), and references immutable audit
  records (written by the Audit Client). `tenant_id` leads all tenant-scoped
  indexes (`ADR-0011`).
- **Redis:** session/epoch state (owned by IAM), rate-limit counters, idempotency
  reservations, hot RBAC/tenant/config cache and live pub/sub fan-out. Never the
  sole durable store for incidents, audit or notification catch-up.
- **Blob archive:** referenced indirectly through evidence provenance refs; never
  served directly by the API.
- All timestamps are UTC; `event_time`, `ingest_time` and processing timestamps
  remain distinct in returned data.

## 12. Component Technical Stack Matrix

| Layer | Phase 1 MVP | Phase 2+ target |
| :--- | :--- | :--- |
| Language | Python 3.12 | Same |
| HTTP framework | FastAPI (async), Starlette | Same |
| Data validation | Pydantic v2 | Same |
| Async runtime | asyncio, `uvicorn`/`gunicorn` workers | Horizontal replicas behind LB |
| API contract | OpenAPI 3.1 authored in `contracts/`; generated models/routes; TS client generation | Same |
| WebSocket | FastAPI/Starlette WebSocket + single-use ticket | Dedicated real-time gateway / managed pub/sub |
| Real-time fan-out | Redis Pub/Sub; durable catch-up via PostgreSQL log | Managed pub/sub + HA PostgreSQL |
| Auth | PyJWT verification; tokens issued by IAM | External IdP/SSO tokens |
| Rate limiting | Redis sliding-window counters | Redis Cluster / managed |
| Idempotency | Redis `SET NX EX` + PostgreSQL unique backstop | Same, scaled |
| System of record | PostgreSQL 16 (JSONB, typed indexes, `tenant_id` leading) | Managed HA PostgreSQL |
| Ephemeral state | Redis 7 | Redis Cluster / managed |
| Observability | structlog JSON, OpenTelemetry, Prometheus | Centralized stack |
| Testing | pytest, `httpx`/ASGI test client, schemathesis/contract tests | Expanded E2E and load tests |

## 13. Architectural Qualities

### 13.1 Extensibility

- REST and WebSocket transports sit behind interfaces; an external gateway,
  SSE or managed pub/sub can replace the transport without changing domain
  contracts.
- Typed downstream service clients contain domain-service evolution.
- Contract-first OpenAPI/JSON schemas in `contracts/` with generated models keep
  server and clients in sync.
- Resource handlers are modular; new endpoints or machine consumers are added
  without touching unrelated resources.
- Role/scope-driven authorization lets new roles and permissions be added
  without changing handlers.

### 13.2 High Availability and Resilience

- Stateless HTTP replicas scale horizontally behind a load balancer; no
  server-side session affinity for REST.
- WebSocket fan-out via Redis Pub/Sub lets any replica serve any session;
  per-user/per-tenant connection caps bound resource use.
- Durable notification log enables reconnect catch-up without assuming gap-free
  delivery; polling fallback preserves usability.
- Timeout-bounded downstream calls with circuit breakers, retry with backoff for
  idempotent reads, and idempotency keys for safe mutation retries.
- Degraded modes: per-replica rate limiting when Redis is unavailable, explicit
  enrichment-unavailable state, and fail-closed security-sensitive mutations
  when audit is unavailable.

### 13.3 Resource Sustainability

- Cursor pagination with bounded default/maximum page sizes and selective field
  projection reduce payloads and query cost.
- Response compression and no unnecessary full-payload push frames.
- Redis TTLs bound idempotency reservations, rate-limit windows and hot caches.
- Notification-log retention is bounded; older catch-up requests fall back to
  REST refresh.
- Per-user and per-tenant rate limits and connection caps protect capacity.
- No heavy search/graph components in the MVP; right-sized single-host
  deployment.

## 14. Key Trade-Offs and ADRs

| # | Decision | Recommendation | Source |
| :--- | :--- | :--- | :--- |
| 1 | Gateway ownership | Dedicated stateless Console API container with modular routers | This doc |
| 2 | Versioning transport | URL path `/api/v1` | This doc; `ADR-0017` |
| 3 | Concurrency control | Incident `version` + `expected_version`/`If-Match`; 409 on mismatch | This doc; `ADR-0018` |
| 4 | Idempotency | Redis `SET NX EX` (24 h) + PostgreSQL unique backstop | This doc; `ADR-0018` |
| 5 | Rate limiting | Layered Redis sliding-window per user then tenant; 429 + Retry-After | This doc; `ADR-0019` |
| 6 | Real-time catch-up | Durable per-tenant notification log + Redis Pub/Sub live fan-out | `ADR-0008`, this doc |
| 7 | Detection content tenancy | `platform`/`tenant` scope with per-tenant `active_version` pointer | This doc; `ADR-0020` |
| 8 | Evidence exposure | Paginated evidence + server-side DAT-004 redaction; role-based unmask | This doc; `ADR-0021` |
| 9 | Contract authoring | Contract-first OpenAPI 3.1 in `contracts/`; generated models/clients | This doc; `ADR-0017` |
| 10 | WebSocket auth | REST-issued single-use ticket (30 s TTL) + connection caps | `ADR-0008` addendum |
| 11 | Audit granularity | Audit mutations + authz failures/cross-tenant; not routine reads | This doc; `IAM-008` |
| 12 | Platform admin scope | Explicit `scopes` claim plus role; tenant access enumerated | `ADR-0011`, this doc |
| 13 | Agent operational actions | Design contract now; Command Dispatcher feature-gated off | This doc; `BKD-011` |

ADRs approved in Gate 2 (2026-11-26):

- `ADR-0017`: Console API versioning and contract-first authoring.
- `ADR-0018`: Idempotency and optimistic concurrency for mutating APIs.
- `ADR-0019`: Rate limiting and tenant quotas.
- `ADR-0020`: Detection content tenancy and activation.
- `ADR-0021`: Evidence access and redaction.
- `ADR-0008` addendum: single-use WebSocket ticket authentication.

Existing related ADRs: `ADR-0008` (WebSocket push), `ADR-0010` (agent bearer
tokens), `ADR-0011` (application-level tenant isolation), `ADR-0012` (OCSF
versioning).

## 15. Phase 1 Interface Handoff for `@mdr-contract`

1. OpenAPI 3.1 specification and resource schemas for auth/session, incidents,
   evidence, agents/devices, detection content, admin, notifications and audit.
2. Standard JWT claim set and `scopes` catalogue consumed by the API.
3. Standard error envelope (stable `code`, `message`, `trace_id`, `details`) and
   HTTP status mapping.
4. Pagination, filtering and sorting conventions with cursor format and bounds.
5. Idempotency-Key header contract and replayed-outcome representation.
6. Optimistic-concurrency contract (`version`, `expected_version`/`If-Match`,
   409 payload).
7. Rate-limit response headers (`Retry-After`, `X-RateLimit-*`) and quota
   configuration schema.
8. WebSocket ticket endpoint contract, notification frame schema and durable
   catch-up cursor contract (including `catchup_truncated`).
9. Incident summary/detail DTOs that keep detection confidence, MITRE mapping
   confidence and risk score distinct, and expose `classification_category`,
   `rag_suggested_techniques[]` and `confirmed_mitre_techniques[]` separately.
10. Evidence DTOs with redaction/masking metadata and provenance references.
11. Detection content scope (`platform`/`tenant`), `active_version` pointer,
    validation result and activation/rollback DTOs.
12. Agent operational action request/status DTOs (Future, feature-gated off).
13. Role/scope-to-permission matrix and delegation-aware authorization
    metadata.
14. Golden fixtures for incident lists, updates/conflicts, rate limits,
    catch-up, redaction and detection-content lifecycle.

## 16. Open Items

None blocking Gate 2. `ADR-0017` to `ADR-0021` and the `ADR-0008` addendum are to
be approved in the same Gate 2 as this document. Agent operational actions
(`API-004` Future) and full detection-content editing are explicitly Phase 2+
deliverables. Numeric baselines beyond those fixed by `API-005`/`API-007` remain
configuration owned by product/security leads and do not change this design.

## 17. Gate 2 Status

This architecture is `APPROVED - ALL PHASES` with Gate 2 Approval recorded on 2026-11-26. Gate 2 is locked; `/contract` (Gate 3) is now unlocked.
