# MDR UI Console Architecture (Analyst & Admin Console)

Version: 1.1
Status: APPROVED - ALL PHASES
Gate 2 Approval: 2026-11-26
Scope: Phase 1 Windows MVP analyst/admin console, with Phase 2+ scale-out seams.
Gate 1 Reference: `docs/requirements/components/UI_Console_Requirements.md`
(`UI-001` to `UI-008`), approved `APPROVED - ALL PHASES` on 2026-11-18; related
`MDR-009`, `MDR-015`, `API-001` to `API-006`, `INC-002` to `INC-008`,
`NTF-001` to `NTF-006`, `IAM-004`, `SEC-006`, `OBS-001`, and the approved role
catalogue in `docs/requirements/MDR_Glossary.md`.
Related: `docs/architecture/MDR_End_to_End_Architecture.md`,
`docs/architecture/MDR_Backend_Gateway_Architecture.md`,
`docs/architecture/MDR_IAM_Tenancy_Architecture.md`,
`docs/architecture/MDR_Data_Lifecycle_Architecture.md`,
`docs/adr/ADR-0008`, `ADR-0011`, `ADR-0012`.

## 1. Purpose and Audience

This document defines the analyst and administrative web console: authentication
and tenant context, agent/device and incident views, incident investigation and
workflow, real-time updates, administrative and content-operation views, and the
safe-rendering rules for untrusted telemetry. Concrete API shapes and WebSocket
frames are owned by `@mdr-contract`; this document fixes the UI architecture and
its boundaries.

Audience: `@mdr-architect`, `@mdr-contract`, `@frontend-engineer`,
`@backend-engineer`, `@unit-test-engineer`, `@integration-test-engineer`,
`@cicd-engineer`.

## 2. Holistic Scope and Phased Boundaries

### 2.1 Phase 1 (Windows MVP)

- Authenticate users before any protected view; enforce the canonical roles and
  tenant scoping (`UI-003`, `IAM-004`).
- Provide agent/device visibility: registered agents, connection status and
  last-seen, device profiles, agent details and operational health (`UI-001`).
- Provide incident visibility and investigation: current and historical
  incidents, summary/severity/risk score, affected devices/users/evidence,
  MITRE ATT&CK context and recommended next steps where available, and
  investigation history (`UI-002`).
- Provide incident workflow actions: status changes, assignment, investigation
  notes, resolution/closure reasons, false-positive determination and permitted
  reopen, all recorded in incident audit history (`UI-007`).
- Provide administrative views for tenants, users/roles, delegations, audit,
  notification preferences and detection-content status (`UI-004`, `UI-006`,
  `UI-008`).
- Provide real-time console updates via WebSocket push with catch-up on
  reconnect, with polling fallback (`MDR-015`, `ADR-0008`).
- Render all telemetry as untrusted text with strict XSS protection (`SEC-006`).
- Agent operational status is **read-only** in the MVP; action requests
  (health/diagnostics/policy update) are deferred (`UI-005` is P1/Future).

### 2.2 Phase 2+ (Future)

- Agent operational action requests (health, diagnostics, policy update) with
  operation history (`UI-005`).
- Full detection-content editor (author/edit templates and maps) in addition to
  view/activate/rollback.
- Advanced dashboards, saved filters, bulk operations and export.
- Enhanced accessibility, localization and responsive/mobile layouts.
- SSO-driven login and richer role/delegation management surfaces.

### 2.3 Seams Preserved

- Typed API client isolated behind a data-access layer so API changes are
  contained.
- Role- and tenant-aware route/view gating driven by the approved role
  catalogue; server remains authoritative.
- Real-time transport behind a client interface so WebSocket can be replaced or
  supplemented by polling without changing views.
- Rendering safety centralized in shared components, not per-view ad hoc.

## 3. System Context and External Boundaries

```mermaid
flowchart LR
  subgraph Browser["Browser (SPA)"]
    SHELL["App Shell / Router"]
    AUTHZ["Role + Tenant Guards"]
    VIEWS["Views:<br/>Agents, Incidents,<br/>Investigation, Admin"]
    RT["Real-time Client<br/>(WS + catch-up)"]
    SAFE["Safe Rendering<br/>Components"]
  end
  GW["Console API Gateway<br/>REST + WebSocket"]
  IDP["Auth Service<br/>(IAM)"]
  INC["Incident Service"]
  AGT["Agent / Device Service"]
  DET["Detection Content Service"]
  NTF["Notification Service"]
  RAG["MITRE RAG<br/>(enrichment)"]
  AUD[("Audit Store")]

  SHELL --> AUTHZ --> VIEWS
  VIEWS --> SAFE
  VIEWS -->|"REST (typed client)"| GW
  RT <-->|"WSS push + catch-up"| GW
  GW --> IDP
  GW --> INC
  GW --> AGT
  GW --> DET
  GW --> NTF
  INC --> RAG
  GW --> AUD
```

External boundaries:

- **Console API gateway:** the only backend the browser talks to; enforces JWT
  auth, tenant scoping and RBAC; exposes REST and authenticated WebSocket
  (`BKD-006`, `BKD-008`, `ADR-0008`).
- **Auth service (IAM):** login, MFA, token refresh and session revocation.
- **Incident service:** incident lists, details, evidence, workflow actions and
  investigation history.
- **Agent/device service:** agent roster, connection status, device profiles and
  health.
- **Detection content service:** content identifiers, versions, lifecycle status
  and validation/activation results.
- **Notification service:** delivery status and preference management.
- **MITRE RAG:** enrichment context and recommended next steps (non-blocking;
  the console degrades gracefully when unavailable).
- **Audit store:** identity/access and incident audit history (read-only in UI).

## 4. Component Catalog and Boundaries

| Component | Responsibility | Must not own |
| :--- | :--- | :--- |
| App Shell / Router | Layout, navigation, route registration, error boundaries. | Business logic, authorization authority |
| Auth/Session Client | Login, MFA, token refresh, logout, session-expiry handling. | Password storage, RBAC decisions |
| Tenant Context Guard | Enforce the active tenant-scoped session; trigger re-auth on tenant switch. | Cross-tenant data blending |
| Role/Route Guards | Hide/disable views and controls by role; server remains authoritative. | Granting permissions |
| Typed API Client | Zod-validated REST calls with error mapping and retries. | Caching policy (delegated to query layer) |
| Server-State Layer (React Query) | Cache, refetch, invalidation and pagination for server data. | Persisting sensitive data to localStorage |
| Real-Time Client | WebSocket subscription, reconnect, catch-up cursor, polling fallback. | Business rule evaluation |
| Agent/Device Views | Roster, connection status, profiles and health (read-only actions). | Requesting endpoint actions in MVP |
| Incident Views | Lists, details, evidence and investigation history. | Building incidents or scoring |
| Workflow Actions | Status, assignment, notes, resolution/closure, false-positive, reopen. | Re-implementing incident rules |
| Admin Views | Tenants, users/roles, delegations, audit and notification preferences. | Cross-tenant access without authorization |
| Content Ops View | View content versions/lifecycle; trigger activate/rollback; import/export content bundles. | Editing content in MVP |
| Safe Render Components | Escape/mask untrusted telemetry; sanitize any allowed HTML. | Trusting telemetry or RAG output |
| Observability Hooks | Client error capture and page/operation metrics. | Operational audit records |

The console must never implement detection, correlation, scoring, incident
building or RAG; it presents backend results and submits permitted actions.

## 5. High-Level Data Flows

### 5.1 Authentication and tenant context

```mermaid
sequenceDiagram
  participant U as User
  participant UI as Console SPA
  participant GW as Console API
  participant AUTH as Auth Service

  U->>UI: open console
  UI->>GW: login (username, password)
  GW->>AUTH: authenticate
  AUTH-->>GW: MFA challenge (privileged)
  U->>UI: TOTP code
  UI->>GW: verify MFA
  GW->>AUTH: issue tenant-scoped access JWT + refresh
  AUTH-->>UI: access token (15m) + refresh token
  UI->>UI: store tokens in memory/session (not localStorage secrets)
  U->>UI: switch tenant (MSP/platform admin)
  UI->>GW: request tenant-scoped token for selected tenant
  GW->>AUTH: re-authenticate / issue tenant-scoped token
  AUTH-->>UI: new tenant-scoped token
  UI->>UI: reset cached data for prior tenant
```

- A session is scoped to exactly one tenant at a time; switching tenants triggers
  a re-auth to obtain a tenant-scoped token (`UI-003` AC4/5). No cross-tenant data
  is held in one session.
- Tokens are held in memory/session storage; the UI never stores secrets in
  persistent local storage.
- On 401 the UI re-authenticates; on 403 it shows an access-denied state and does
  not retry blindly.

### 5.2 Incident list with real-time push and catch-up

```mermaid
sequenceDiagram
  participant UI as Console SPA
  participant GW as Console API
  participant WS as WebSocket
  participant INC as Incident Service

  UI->>GW: GET /incidents (filters, page)
  GW->>INC: query tenant incidents
  INC-->>UI: page + cursor
  UI->>WS: subscribe (tenant-scoped, last cursor)
  WS-->>UI: incident.created / incident.updated frames
  UI->>UI: apply to React Query cache, invalidate detail
  Note over UI,WS: reconnect
  UI->>WS: reconnect with last cursor
  WS-->>UI: missed events (catch-up)
  UI->>UI: reconcile without duplicate display
```

- Real-time frames update the server-state cache; the UI reconciles by incident
  id and cursor, so reconnects never duplicate entries (`ADR-0008`, `MDR-015`).
- If WebSocket is unavailable, the UI falls back to polling with backoff and
  surfaces a degraded-connection indicator.
- Catch-up uses a durable cursor supplied by the backend; the UI never assumes
  gap-free delivery.

### 5.3 Incident investigation

```mermaid
flowchart LR
  LIST["Incident list<br/>(status, severity, risk)"] --> DETAIL["Incident detail<br/>summary, severity, risk, status"]
  DETAIL --> ENT["Affected devices<br/>and users"]
  DETAIL --> EV["Evidence<br/>(lazy, paginated)"]
  DETAIL --> MITRE["MITRE ATT&CK context<br/>+ next steps (if available)"]
  DETAIL --> HIST["Investigation history<br/>and audit"]
  DETAIL --> ACT["Workflow actions"]
```

- Summary, severity, risk score, status, affected entities and ATT&CK context
  load eagerly; heavy raw evidence loads lazily with pagination.
- The detail view shows `classification_category` and distinguishes automated
  `rag_suggested_techniques[]` from analyst-confirmed
  `confirmed_mitre_techniques[]`; retroactive tagging requires rationale and is
  audited (`INC-009`).
- If RAG enrichment is unavailable, the detail view shows a "context unavailable"
  state without blocking investigation (`MIT-*` non-blocking).
- All evidence and telemetry render through safe components (`SEC-006`).

### 5.4 Workflow actions

```mermaid
sequenceDiagram
  participant A as Analyst
  participant UI as Console SPA
  participant GW as Console API
  participant INC as Incident Service
  participant AUD as Audit Store

  A->>UI: change status / assign / add note / close
  UI->>GW: POST workflow action (tenant-scoped)
  GW->>INC: validate role + incident state
  INC->>AUD: append incident audit entry
  INC-->>UI: updated incident
  UI->>UI: update cache + timeline
```

- Actions are allowed only by permitted roles; the server validates role and
  incident state (the UI hiding a control is not authorization).
- Every action is recorded in incident audit history (`UI-007` AC5).
- Optimistic updates are reconciled against the server response; failures roll
  back and display an error.

### 5.5 Detection content operations

- The content-ops view lists content identifiers, versions, lifecycle status and
  validation/activation results (`UI-006` AC3/4).
- Content administrators can trigger activate/rollback; the UI shows validation
  results and requires confirmation.
- For the MVP, content administrators can import and export versioned content
  bundles; imported bundles are validated before activation (`UI-006`,
  `ADR-0029`).
- Full authoring/editing is deferred to Phase 2+.
- All activation/rollback actions are audited by the backend.

### 5.6 Notification preferences

- Authorized users enable/disable supported channels, manage recipients and
  severity-based preferences, and send a test notification with confirmation
  (`UI-008`).
- Changes are persisted by the notification service and recorded in the audit
  trail (`UI-008` AC5).
- The UI does not deliver notifications; it only manages preferences and views
  delivery status.

### 5.7 Failure, retry and degraded handling

- Network/API errors map to clear states: 401 re-auth, 403 access-denied, 429
  backoff, 5xx retry with exponential backoff and jitter.
- WebSocket loss falls back to polling and shows a degraded indicator; reconnect
  uses the last durable cursor for catch-up.
- Error boundaries isolate view failures so one broken view does not blank the
  app.
- Stale data is labeled with last-updated time; the UI never silently presents
  stale data as live.

## 6. Routing and View Map

| Route | View | Minimum role | Notes |
| :--- | :--- | :--- | :--- |
| `/login`, `/mfa` | Authentication | Anonymous | Rate-limited, lockout-aware |
| `/` | Overview / dashboard | Read-Only Analyst | Tenant-scoped summary |
| `/agents`, `/agents/:id` | Agents and devices | Read-Only Analyst | Read-only actions in MVP |
| `/incidents` | Incident list | Read-Only Analyst | Filters: status, severity |
| `/incidents/:id` | Investigation | Read-Only Analyst | Workflow controls gated by role |
| `/admin/tenants` | Tenant management | Platform/MSP Admin | Authorized tenants only |
| `/admin/users`, `/admin/roles` | Users and roles | Tenant/Platform Admin | Scoped to authorized tenants |
| `/admin/delegations` | MSP delegation | MSP/Tenant Admin | Time-bounded grants |
| `/admin/detection-content` | Content ops | Detection-Content Admin | View + activate/rollback + import/export |
| `/admin/notifications` | Notification preferences | Tenant Admin | Channels, recipients, severity |
| `/audit` | Audit history | Tenant/Platform Admin | Read-only, tenant-scoped |

- Route guards are convenience gating; the backend enforces authorization.
- Unauthorized routes render an access-denied state without leaking data.
- ATT&CK coverage views and the overview dashboard exclude non-MITRE activity
  from coverage metrics and report non-MITRE volumes separately (`OBS-004`).

## 7. Authentication, Session and Tenant Context

- Login, MFA and token refresh are handled by the auth/session client; passwords
  are never handled or stored by the UI beyond the login request.
- The canonical roles drive view/control visibility: Platform Administrator, MSP
  Administrator, Tenant Administrator, SOC Analyst, Read-Only Analyst,
  Detection-Content Administrator (`IAM-004`, glossary).
- One active tenant per session; switching tenant requires a tenant-scoped token
  (re-auth). MSP/platform admins see only explicitly authorized tenants
  (`UI-003` AC5).
- Session expiry returns the user to authentication and clears cached data.
- Logout revokes the refresh token and clears in-memory/session state.

## 8. Real-Time Updates and Catch-Up

- Authenticated, tenant-scoped WebSocket subscription for incident and alert
  events (`ADR-0008`).
- Frames are applied to the server-state cache with id-based reconciliation.
- Reconnect uses a durable cursor for catch-up; missed events are replayed and
  deduplicated (`MDR-015`).
- Polling fallback with backoff when WebSocket is unavailable; a visible
  connection-state indicator distinguishes live, reconnecting and polling.
- The UI never treats stream arrival order as business truth; server data is
  authoritative.

## 9. XSS-Safe Rendering of Untrusted Telemetry

- All telemetry (command lines, paths, registry values, scripts, hostnames,
  usernames) and RAG output are treated as hostile input (`SEC-006`).
- Render as escaped plain text by default; use `<pre>`/`<code>` for raw values.
- Never use `dangerouslySetInnerHTML` for telemetry or RAG content. If any HTML
  is unavoidable, sanitize with a strict allowlist (e.g., DOMPurify) and render
  in an isolated container.
- Enforce a strict Content-Security-Policy; disallow inline scripts.
- Redact/mask sensitive fields per the shared redaction rules; full values are
  never displayed where policy requires masking (`DAT-004`).
- No endpoint-remediation or unrestricted remote-execution controls are exposed
  (`UI-005` AC7).

## 10. Incident Investigation UX

- Incident detail shows summary, severity, risk score, status, affected
  devices/users, evidence, ATT&CK context, recommended next steps where
  available, and investigation/audit history (`UI-002`).
- Evidence is lazy-loaded and paginated; raw event views link to Gold events and
  provenance refs where permitted.
- Detection confidence, MITRE mapping confidence and risk score are displayed as
  distinct concepts (no implied equivalence).
- Filters by status and severity are first-class (`UI-002` AC7).

## 11. Incident Workflow Actions

- Status update, assignment, notes, resolution/closure reasons, false-positive
  determination and permitted reopen (`UI-007`).
- Controls are role-gated in the UI and re-validated by the backend.
- Actions are optimistic with reconciliation and rollback on failure; every
  successful action appears in the incident audit history.

## 12. Admin, Audit, Notification and Content Operations

- **Tenant/admin:** view authorized tenants; manage users/roles within scope;
  administrative activity is traceable for audit (`UI-004`).
- **Audit:** read-only incident audit history and analyst actions; tenant-scoped,
  role-restricted (`UI-006`).
- **Notification:** delivery status by incident/channel; channel/recipient/
  severity preferences; test notification (`UI-006`, `UI-008`).
- **Content ops:** content identifiers, versions, lifecycle status and
  validation/activation results; activate/rollback for content admins
  (`UI-006`).

## 13. Accessibility and Responsiveness

- Target WCAG 2.1 AA for interactive views (keyboard navigation, focus
  management, ARIA, contrast).
- Responsive layout optimized for analyst workstations; tables degrade to cards
  on narrow viewports.
- Motion respects reduced-motion preferences; destructive actions require
  explicit confirmation.

## 14. Security and Tenant Isolation

- `tenant_id` is derived from the verified token; the UI never accepts a tenant
  from URL/body for authorization (`BKD-004`, `ADR-0011`).
- Cross-tenant data is never combined in one session; tenant switch requires a
  new tenant-scoped token.
- Server is authoritative for RBAC and tenant scoping; UI gating is defense in
  depth only.
- Tokens held in memory/session storage, never in persistent local storage;
  secrets never logged.
- Strict CSP, dependency scanning and pinned lockfiles for the frontend build.
- Untrusted telemetry and RAG output are escaped/sanitized before display.

## 15. Observability

- Client error capture with view/route context; no secrets or raw telemetry in
  logs (`OBS-001`).
- Metrics: page load, view errors, API error rates, WebSocket reconnect rate,
  catch-up gaps, action failures (`OBS-002`).
- Trace correlation via `trace_id` where the API supplies it; the UI does not
  invent trace ids.
- Operational telemetry is separate from audit; the UI never writes audit
  records directly.

## 16. Deployment Topology

- **Phase 1:** static SPA build served from a lightweight web server or CDN on
  the single host; runtime configuration injected via environment at build/serve
  time; backend access only through the console API gateway.
- **Phase 2+:** CDN-hosted static assets; gateway behind load balancer; multiple
  API replicas; no UI coupling to broker or database topology.

## 17. Component Technical Stack Matrix

| Layer | Phase 1 MVP | Phase 2+ target |
| :--- | :--- | :--- |
| Language | TypeScript | Same |
| UI runtime | React 18 | Same |
| Build tooling | Vite | Same |
| Routing | React Router | Same |
| Server state | TanStack Query (React Query) | Same |
| Validation | Zod runtime validation of API responses | Same |
| Styling/components | Tailwind CSS + accessible primitives (Radix UI) | Expanded design system |
| Real-time | Native WebSocket + reconnect/catch-up client | Same, optional SSE/multi-transport |
| HTML sanitization | DOMPurify (only where HTML is unavoidable) | Same |
| API transport | REST/JSON over HTTPS + WSS | Same |
| Testing | Vitest, React Testing Library, Playwright | Same, expanded E2E |
| Observability | Error boundary + client telemetry hooks | Same, centralized |
| Packaging | Static build served by web server/CDN | CDN edge |

## 18. Architectural Qualities

### 18.1 Extensibility
- Typed API client behind a data-access layer; API evolution is contained.
- Role/tenant guards driven by the role catalogue; new roles/views added without
  touching unrelated views.
- Real-time transport behind an interface; polling/SSE can supplement WebSocket.
- Shared safe-render components reused across views.

### 18.2 High Availability and Resilience
- Stateless SPA served from static assets; no server-side session affinity.
- WebSocket reconnect + durable-cursor catch-up + polling fallback.
- Error boundaries isolate view failures; API retries with backoff; 401/403
  handled explicitly.
- Degraded states for unavailable enrichment and real-time connectivity.

### 18.3 Resource Sustainability
- Code-splitting and lazy-loaded evidence reduce initial payload.
- Server-state caching avoids redundant fetches; bounded pagination.
- No heavy global state or unnecessary client-side search/indexing.

## 19. Key Trade-Offs and Decisions (Confirmed)

| # | Decision | Choice | Source |
| :--- | :--- | :--- | :--- |
| 1 | Rendering model | React + TypeScript SPA (Vite), client-side routing | This doc |
| 2 | Server state | TanStack Query + Zod-validated typed client | This doc |
| 3 | Tenant switching | Re-auth per tenant; one tenant per session | `UI-003`, this doc |
| 4 | Real-time | WebSocket push + catch-up; polling fallback | `ADR-0008`, `MDR-015` |
| 5 | Content ops | View + activate/rollback + import/export in MVP; editor deferred | `UI-006`, `ADR-0029` |
| 6 | Agent ops | Read-only status in MVP; action requests deferred | `UI-005`, this doc |
| 7 | XSS safety | Escaped text by default; DOMPurify only if HTML unavoidable; CSP | `SEC-006` |
| 8 | Authorization | Server authoritative; UI gating is defense in depth | `UI-003`, `IAM-004` |
| 9 | Token storage | In-memory/session only; no persistent local-storage secrets | `IAM-006` |
| 10 | Accessibility | WCAG 2.1 AA, responsive analyst layout | This doc |
| 11 | Tenant isolation | App-level leading `tenant_id`; RLS later | `ADR-0011` |

## 20. Related Decisions (ADRs)

- `ADR-0008`: WebSocket console real-time push.
- `ADR-0011`: Application-level tenant isolation.
- `ADR-0012`: OCSF schema versioning, rollout and reprocessing.
- `ADR-0025`: Front-end rendering and real-time strategy.
  The decision is fixed in §8, §9 and §19.

## 21. Phase 1 Interface Handoff for @mdr-contract

1. REST/OpenAPI contract for agents, devices, incidents, evidence, workflow
   actions, tenants, users/roles, delegations, audit, notifications and content
   ops.
2. WebSocket notification frame schema and durable catch-up cursor contract.
3. Token/session contract used by the console (access/refresh, tenant-scoped
   switching).
4. Typed error envelope and status codes (401/403/404/409/429/5xx) with
   user-safe messages.
5. Pagination, filtering and sorting conventions for lists and evidence.
6. Normalized DTOs for incident summary, risk/confidence fields and ATT&CK
   context (keeping detection confidence, mapping confidence and risk distinct).
7. Detection-content status/validation/activation DTOs.
8. Notification preference and delivery-status DTOs.
9. Safe-rendering field metadata (which fields are sensitive/redactable).
10. Role-to-view/permission matrix consumed by UI guards.
11. Golden fixtures for incident lists, investigation, workflow actions,
    real-time catch-up and XSS/redaction cases.

## 22. Open Items

None blocking Gate 2. `ADR-0011` and `ADR-0012` are to be approved in the same
Gate 2 as this document. Agent operational action requests (`UI-005`) and the
full detection-content editor are explicitly Phase 2+ deliverables. Numeric NFR
baselines and final accessibility audit remain product/UX-owned and do not change
this design.

## 23. Gate 2 Status

This architecture is `APPROVED - ALL PHASES` with Gate 2 Approval recorded on 2026-11-26. Gate 2 is locked; `/contract` (Gate 3) is now unlocked.
