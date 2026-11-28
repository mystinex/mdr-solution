# MDR IAM Tenancy and Identity Architecture (Tenants, Users, Agents, Delegation)

Version: 1.0
Status: APPROVED - ALL PHASES
Gate 2 Approval: 2026-11-18
Scope: Phase 1 Windows MVP IAM, with Phase 2+ federation and residency seams.
Gate 1 Reference: `docs/requirements/components/IAM_Tenancy_Identity_Requirements.md`
(`IAM-001` to `IAM-008`), approved `APPROVED - ALL PHASES` on 2026-11-18; related
`MDR-011`, `SEC-002`, `SEC-005`, `SEC-008`, `DAT-003`, `DAT-007`, `AUD-001`,
`AUD-002`, and the approved role catalogue in `docs/requirements/MDR_Glossary.md`.
Related: `docs/architecture/MDR_End_to_End_Architecture.md`,
`docs/architecture/MDR_Backend_Gateway_Architecture.md`,
`docs/architecture/MDR_Data_Lifecycle_Architecture.md`,
`docs/architecture/AGT_Windows_Endpoint_Agent_Architecture.md`,
`docs/adr/ADR-0010`, `ADR-0011`, `ADR-0012`.

## 1. Purpose and Audience

This document defines how the platform isolates tenants and controls who and what
may access the console, API, data and endpoint enrollment. It fixes tenant
lifecycle, user authentication, RBAC, MSP delegation, agent enrollment, session
and credential management, and identity audit boundaries. Concrete token
formats, password policy values and API schemas are owned by `@mdr-contract`.

Audience: `@mdr-architect`, `@mdr-contract`, `@backend-engineer`,
`@frontend-engineer`, `@windows-endpoint-agent`, `@unit-test-engineer`,
`@integration-test-engineer`, `@cicd-engineer`.

## 2. Holistic Scope and Phased Boundaries

### 2.1 Phase 1 (Windows MVP)

- Provision, suspend, reactivate and offboard tenants with a unique immutable
  `tenant_id` and strict isolation (`IAM-001`).
- Authenticate console/API users with unique identities, rate limiting,
  lockout protection, TOTP MFA for privileged roles and bounded sessions
  (`IAM-003`).
- Enforce deny-by-default RBAC over the approved canonical role catalogue with
  least privilege and separate detection-content activation (`IAM-004`).
- Support MSP personnel access only through explicit, time-bounded, revocable,
  audited delegation (`IAM-005`).
- Enroll agents with tenant-scoped, time-bounded, single-use, revocable
  enrollment credentials and bind the resulting identity to tenant, agent and
  device (`IAM-002`).
- Manage sessions, tokens and service credentials with expiry, revocation and
  rotation without service interruption (`IAM-006`).
- Record authentication, authorization, delegation, tenant and credential events
  in an immutable audit trail (`IAM-008`, `DAT-007`).

### 2.2 Phase 2+ (Future)

- Enterprise identity federation and SSO (SAML/OIDC) with automated directory
  provisioning/de-provisioning and group-to-role mapping (`IAM-007`).
- WebAuthn/passkey MFA and stronger step-up authentication.
- Custom per-tenant roles and fine-grained permission sets.
- Multi-region identity data with residency controls (`DAT-006`).

### 2.3 Seams Preserved

- Authentication provider behind an interface so a self-hosted provider can be
  replaced by an external IdP without changing authorization or business logic.
- Roles map to permission sets so new roles are added without touching
  detection, scoring or incident logic (`IAM-004` AC7).
- Tenant isolation keys (`tenant_id`) remain the same when RLS is added in
  Phase 2+ (`ADR-0011`).
- Delegation and enrollment are explicit records, not implicit role grants.

## 3. System Context and External Boundaries

```mermaid
flowchart LR
  subgraph Users["Users / Console"]
    PA["Platform Admin"]
    MSP["MSP Admin"]
    TA["Tenant Admin"]
    AN["SOC / Read-Only Analyst"]
    DCA["Detection-Content Admin"]
  end
  CON["Admin Console /<br/>Analyst Console"]
  GW["Console API Gateway<br/>JWT + RBAC"]
  AUTH["Auth Service<br/>login, MFA, tokens"]
  RBAC["Authorization /<br/>RBAC Service"]
  TEN["Tenant Registry"]
  DEL["MSP Delegation<br/>Service"]
  ENR["Agent Enrollment<br/>Service"]
  SESS[("Redis<br/>sessions, epoch,<br/>revocation, AOF")]
  PG[("PostgreSQL<br/>tenants, users, roles,<br/>delegations, enrollments")]
  SEC[("Secret Manager")]
  AUD[("Immutable Audit<br/>Store")]
  AG["Windows Endpoint Agent"]

  PA --> CON
  MSP --> CON
  TA --> CON
  AN --> CON
  DCA --> CON
  CON --> GW
  GW --> AUTH
  GW --> RBAC
  GW --> TEN
  GW --> DEL
  AUTH --> SESS
  AUTH --> PG
  AUTH --> SEC
  AUTH --> AUD
  RBAC --> PG
  TEN --> PG
  DEL --> PG
  ENR --> PG
  ENR --> SEC
  ENR --> AUD
  AG -->|"enrollment token /<br/>agent bearer token"| ENR
  GW --> AUD
```

External boundaries:

- **Console / Analyst / Admin UI:** tenant-scoped clients; never trusted for
  tenant or role claims.
- **Console API gateway:** verifies JWTs, derives `tenant_id` from verified
  claims, enforces RBAC and rejects mismatches.
- **Auth service:** self-hosted in the MVP; login, MFA, token issuance and
  revocation.
- **Authorization/RBAC service:** canonical roles and deny-by-default
  permission checks.
- **Tenant registry:** tenant lifecycle state and the immutable `tenant_id`.
- **MSP delegation service:** explicit, time-bounded, revocable grants.
- **Agent enrollment service:** enrollment credential validation and per-agent
  token issuance.
- **Redis:** sessions, session epoch and revocation state, with AOF.
- **PostgreSQL:** tenants, users, roles, delegations, enrollments and audit
  metadata.
- **Secret manager:** agent/service secrets and signing keys; never hardcoded.
- **Immutable audit store:** identity and access audit records (`DAT-007`).
- **Endpoint agents:** outbound-only clients that present enrollment and agent
  bearer tokens.

## 4. Component Catalog and Boundaries

| Component | Responsibility | Must not own |
| :--- | :--- | :--- |
| Tenant Registry | Create/suspend/reactivate/offboard tenants; own immutable `tenant_id` and lifecycle state. | User authentication, detection logic |
| Auth Service | Verify credentials, enforce MFA, issue/refresh/revoke sessions and tokens. | Authorization decisions |
| Authorization / RBAC Service | Canonical roles, permission sets, deny-by-default checks, delegation-aware decisions. | Authentication, tenant data content |
| MSP Delegation Service | Create/expire/revoke explicit time-bounded grants; expose delegated activity. | Implicit cross-tenant access |
| Agent Enrollment Service | Validate enrollment credentials; bind and issue per-agent bearer tokens. | Telemetry processing |
| Session/Token Store | Hold session, epoch and revocation state; support rotation. | Durable audit (kept in audit store) |
| Secret Manager Adapter | Store/rotate signing keys, agent secrets and service credentials. | Business logic |
| Identity Audit Writer | Emit immutable identity/access audit records. | Authentication itself |
| Console API Gateway | JWT verification, tenant claim enforcement, RBAC call, mismatch rejection. | Business/detection logic |

IAM must never own detection, correlation, scoring, incident building or RAG.

## 5. High-Level Data Flows

### 5.1 Tenant provisioning and lifecycle

```mermaid
sequenceDiagram
  participant PA as Platform Admin
  participant API as Console API
  participant TEN as Tenant Registry
  participant AUTH as Auth Service
  participant DB as PostgreSQL
  participant AUD as Audit Store

  PA->>API: provision tenant + initial admin
  API->>TEN: create tenant (immutable tenant_id)
  TEN->>DB: persist tenant + state=active
  TEN->>AUTH: create initial tenant admin + invitation
  AUTH->>DB: persist user + role=Tenant Administrator
  TEN->>AUD: tenant_provisioned
  PA->>API: suspend / reactivate / offboard
  API->>TEN: lifecycle transition
  TEN->>AUTH: revoke sessions/credentials on suspend or offboard
  TEN->>AUD: tenant_lifecycle_changed
```

- States: `provisioning` -> `active` -> `suspended` -> `active`, and
  `active`/`suspended` -> `offboarding` -> `offboarded`.
- Suspension blocks tenant access (revokes active sessions and agent tokens) but
  preserves data per retention (`IAM-001` AC3).
- Reactivation restores access to retained data (`IAM-001` AC4).
- Offboarding invokes the DAT-003 deletion orchestrator (`IAM-001` AC5) and
  disables all credentials.
- `tenant_id` is a server-generated immutable identifier; it is never reused.

### 5.2 User authentication and session lifecycle

```mermaid
sequenceDiagram
  participant U as User
  participant API as Console API
  participant AUTH as Auth Service
  participant SESS as Redis (sessions)
  participant AUD as Audit Store

  U->>API: login (username, password)
  API->>AUTH: verify credentials (argon2id)
  AUTH->>AUD: auth_attempt(success/failure)
  alt privileged role and MFA enrolled
    AUTH-->>U: MFA challenge
    U->>AUTH: TOTP code
    AUTH->>AUD: mfa_verified
  end
  AUTH->>SESS: create session + refresh token (hashed)
  AUTH-->>API: access JWT (15m) + refresh token
  API-->>U: session
  U->>API: request with access JWT
  API->>API: verify JWT, tenant claim, epoch, RBAC
  U->>AUTH: refresh (opaque token)
  AUTH->>SESS: validate + rotate refresh token
  AUTH-->>U: new access JWT + rotated refresh token
```

- Passwords are stored with **argon2id** (memory-hard, `SEC-008`).
- Privileged roles (Platform, MSP, Tenant, Detection-Content administrators)
  require **TOTP MFA**; recovery codes are single-use and audited.
- Sessions expire after **30 minutes of inactivity** and a **12-hour absolute
  lifetime** (`IAM-003` AC4).
- Access tokens are short-lived **JWTs (15 minutes)**; refresh tokens are opaque,
  stored hashed, single-use with rotation to detect replay.
- Permission changes or user deactivation increment a **session epoch** and
  revoke refresh tokens, invalidating affected sessions immediately
  (`IAM-006` AC6).

### 5.3 Agent enrollment

```mermaid
sequenceDiagram
  participant TA as Tenant Admin
  participant API as Console API
  participant ENR as Enrollment Service
  participant AG as Endpoint Agent
  participant DB as PostgreSQL
  participant AUD as Audit Store

  TA->>API: issue enrollment credential (tenant-scoped)
  API->>ENR: create single-use token (24h default, 7d max)
  ENR->>DB: persist hashed token + expiry + tenant
  ENR->>AUD: enrollment_credential_issued
  AG->>ENR: register with enrollment token + device identity
  ENR->>DB: validate token (unused, unexpired, not revoked)
  ENR->>DB: create server-side agent_id/device_id, bind to tenant/device
  ENR->>DB: consume token (single-use)
  ENR-->>AG: signed per-agent bearer token (encrypted at rest on endpoint)
  ENR->>AUD: agent_enrolled
```

- Enrollment credentials are tenant-scoped, time-bounded (24h default, 7d max),
  single-use and revocable (`IAM-002`).
- Invalid, expired, revoked or reused credentials are rejected and recorded.
- `agent_id`/`device_id` are server-generated and bound to the tenant and device;
  they are not derived from endpoint-supplied identifiers (`SEC-002`).
- The per-agent bearer token follows `ADR-0010`; mTLS is a Phase 2+ option.
- The agent stores its secret encrypted at rest (`SEC-002`, `SEC-003`).

### 5.4 Authorization (deny-by-default)

```mermaid
flowchart LR
  REQ["API request + JWT"] --> V["Verify signature, expiry, epoch"]
  V --> C["Extract tenant_id, roles, delegation_id"]
  C --> T{"tenant_id matches<br/>resource tenant?"}
  T -- no --> DENY["403 deny + audit"]
  T -- yes --> R{"Role grants permission?"}
  R -- no --> DENY
  R -- yes --> D{"Delegation valid<br/>(if present)?"}
  D -- no --> DENY
  D -- yes --> ALLOW["Allow + audit (delegated basis if any)"]
```

- Permissions are denied unless explicitly granted to the caller's role
  (`IAM-004` AC2).
- `tenant_id` is always derived from verified claims and must match the target
  resource; mismatches are rejected (`BKD-004`).
- Role assignment and permission changes are restricted to authorized
  administrators and audited (`IAM-004` AC3/4).
- Detection-content activation requires the Detection-Content Administrator role,
  separate from read-only analysis (`IAM-004` AC6).

### 5.5 MSP delegated access

- MSP users receive no tenant access unless an explicit delegation grant exists
  for that tenant (`IAM-005` AC1/5).
- Grants are time-bounded, revocable and restricted to a permission subset.
- Access tokens carry a `delegation_id`; the gateway verifies the grant is active,
  unexpired and scoped to the same tenant.
- Delegated actions record the acting user, tenant, delegation basis and grant id
  (`IAM-005` AC3).
- Customer tenant administrators can view delegated-access activity for their
  tenant (`IAM-005` AC4).

### 5.6 Failure, lockout and degraded handling

- Authentication failures are rate-limited and lockout-protected; lockouts and
  resets are audited (`IAM-003` AC2).
- If the auth/session store is unavailable, new authentication fails closed;
  existing sessions continue until expiry (documented degraded mode).
- Security-sensitive administrative mutations require a durable audit record and
  fail closed if the audit store is unavailable; authentication events are
  durably buffered and retried, and an audit outage is alerted.
- Enrollment validation is atomic: a failure never leaves a partially bound
  agent.
- Revocation is immediate for refresh tokens and session epochs; access tokens
  also carry the epoch so invalidation is effective without waiting for expiry.

## 6. Tenant Model and Isolation

- Each tenant has a unique, immutable `tenant_id` and lifecycle state
  (`IAM-001`).
- `tenant_id NOT NULL` leads composite keys/indexes across PostgreSQL and Redis
  (`ADR-0011`).
- Tenant users and agents are bound to exactly one tenant; cross-tenant access
  requires an explicit grant or delegation.
- Platform and MSP administrators see only the tenants explicitly authorized for
  them (`IAM-004` AC8).
- Suspension blocks access without deleting data; offboarding deletes per
  `DAT-003`.
- Tenant lifecycle actions never expose one tenant's data to another
  (`IAM-001` AC7).

## 7. Authentication

### 7.1 User authentication

- Unique identity per user; no shared accounts (`IAM-003` AC1).
- Credentials stored with argon2id; no reversible storage.
- Rate limiting and lockout with configurable thresholds.
- TOTP MFA required for privileged roles; enrollment, reset and recovery-code
  use are audited.
- Sessions: 30-minute idle timeout and 12-hour absolute lifetime.
- Successful and failed authentication attempts, logouts, lockouts and session
  revocations are audited (`IAM-008`).

### 7.2 Credential reset

- Reset requires identity verification and invalidates all prior sessions
  (`IAM-003` AC6).
- Reset events and session invalidations are audited.
- Privileged-role reset may require a second authorized approver (recommended).

## 8. Authorization and Roles

The approved canonical role catalogue (`MDR_Glossary.md`) is the single
reference:

| Role | Scope | Primary capabilities |
| :--- | :--- | :--- |
| Platform Administrator | Platform-wide, authorized tenants | Tenant provisioning, platform configuration, tenant access |
| MSP Administrator | Assigned customer tenants | Delegated tenant administration and monitoring |
| Tenant Administrator | Own tenant | Tenant configuration, users, notification and retention settings |
| SOC Analyst | Own tenant | Incident investigation, assignment, notes, status, closure |
| Read-Only Analyst | Own tenant | View incidents, evidence, agents and reports |
| Detection-Content Administrator | Platform-wide or assigned tenants | Validate, activate and roll back detection content |

- Roles map to permission sets; authorization is deny-by-default (`IAM-004`).
- New roles can be added by expanding the catalogue and permission mapping
  without changing detection, scoring or incident logic (`IAM-004` AC7).
- Custom per-tenant roles are deferred to Phase 2+; the MVP ships the canonical
  roles only.

## 9. MSP and Delegated Access

- Delegation is an explicit record: `grant_id`, MSP user, `tenant_id`,
  permission subset, `expires_at`, status, creator and basis/reason.
- Grants are time-bounded and revocable; expiry and revocation are audited.
- There is no implicit or inherited access to other tenants (`IAM-005` AC5).
- Tenant administrators can review delegated activity for their tenant.
- Delegated access is visible in identity audit and on the result's audit trail.

## 10. Agent Enrollment and Credential Lifecycle

- Enrollment credentials are tenant-scoped, time-bounded (24h default, 7d max
  configurable), single-use and revocable (`IAM-002`).
- Tokens are stored hashed; reuse, expiry and revocation are rejected and
  recorded.
- Enrollment binds the agent to tenant, agent and device identifiers; IDs are
  server-generated (`SEC-002`).
- Per-agent bearer tokens are signed, tenant/device-bound and rotatable; the
  agent stores secrets encrypted at rest.
- Revocation (agent deactivation, tenant suspension/offboarding) invalidates
  agent tokens.
- mTLS and certificate rotation are Phase 2+ enhancements (`ADR-0010`).

## 11. Session, Token and Service Credential Management

- Sessions and tokens have defined lifetimes and are revocable (`IAM-006`).
- Access JWT (15 min) + opaque refresh (single-use rotation) with a session
  epoch for immediate invalidation.
- Service credentials support dual-secret rotation so rotation causes no service
  interruption.
- Credentials are stored/transmitted only over protected mechanisms; they never
  appear in logs, errors or telemetry (`IAM-006` AC5, `SEC-008`).
- Permission changes and user deactivation invalidate affected sessions.

## 12. Identity and Access Auditing

- Append-only, hash-chained, tamper-evident audit records (`DAT-007`).
- Recorded events include: logins, failed logins, logouts, lockouts, session
  revocations, MFA changes, role/permission changes, delegation changes, tenant
  lifecycle, enrollment credential issuance/revocation and agent enrollment
  (`IAM-008`).
- Records identify actor, action, target, timestamp and tenant (tenant is null
  only for platform-scoped events).
- Audit access is role-restricted and itself audited.
- Identity audit is separate from operational telemetry (`OBS-003`).

## 13. Identity Federation and Provisioning (Phase 2+)

- SSO via standard enterprise protocols (SAML/OIDC) behind the authentication
  provider interface (`IAM-007`).
- Directory provisioning/de-provisioning and group-to-role mapping.
- Prompt de-provisioning revokes access and sessions.
- Federated authentication and provisioning changes are audited.
- The MVP self-hosted provider is swappable without changing RBAC or business
  logic.

## 14. Security and Secrets

- Argon2id password hashing; TOTP MFA for privileged roles (`SEC-008`,
  `IAM-003`).
- Secrets (signing keys, agent secrets, service credentials) via secret manager;
  never hardcoded or logged.
- TLS 1.2+ (TLS 1.3 for agent traffic per `SEC-001`); strict certificate
  validation.
- Parameterized queries only; tenant claims are never taken from request bodies.
- Least privilege and deny-by-default everywhere.
- Access to audit and lifecycle operations is role-restricted and audited.

## 15. Observability

- Structured JSON logs with `timestamp`, `level`, `service`, `env`, `tenant_id`,
  `actor_id`, `trace_id`; secrets and tokens redacted (`OBS-001`).
- Metrics: login success/failure, lockouts, MFA challenges, active sessions,
  revocations, delegation grants active/expired, enrollment successes/failures,
  RBAC denials, audit-write failures (`OBS-002`).
- W3C trace propagation across gateway, auth, RBAC and audit.
- Operational telemetry is separate from identity audit (`OBS-003`).

## 16. Deployment Topology

- **Phase 1:** IAM/auth, RBAC, tenant, delegation and enrollment services as
  separate containers on the single host; Redis (AOF) for sessions/epoch;
  PostgreSQL for durable identity data and audit metadata; secret manager.
- **Phase 2+:** stateless replicated services; external IdP/SSO and SCIM;
  managed Redis/PostgreSQL; multi-region identity data with residency controls.

## 17. Component Technical Stack Matrix

| Layer | Phase 1 MVP | Phase 2+ target |
| :--- | :--- | :--- |
| Runtime | Python 3.12, asyncio | Same |
| Framework | FastAPI, Pydantic v2 | Same |
| Password hashing | argon2id (`argon2-cffi`) | Same |
| Tokens | PyJWT access JWT + opaque refresh | External IdP tokens |
| MFA | TOTP (`pyotp`) | WebAuthn/passkeys |
| Session/revocation | Redis 7 TTL + epoch, AOF | Redis Cluster / managed |
| Identity store | PostgreSQL 16 (`tenant_id` leading keys) | Managed HA PostgreSQL |
| Secrets | Secret manager / KMS-backed key store | Managed KMS |
| Audit | Append-only table + hash chain | WORM storage |
| Federation | Not in MVP | SAML/OIDC + SCIM |
| Observability | structlog, OpenTelemetry, Prometheus | Centralized stack |
| Testing | pytest, auth/RBAC/delegation fixtures | Same, expanded |

## 18. Architectural Qualities

### 18.1 Extensibility
- Authentication provider behind an interface; self-hosted MVP swappable for
  enterprise SSO without touching RBAC.
- Roles map to permission sets; new roles added without changing detection,
  scoring or incident logic (`IAM-004` AC7).
- Delegation and enrollment are explicit records, not hardcoded assumptions.

### 18.2 High Availability and Resilience
- Stateless auth/RBAC services; session state externalized to Redis.
- Immediate revocation via session epoch and refresh-token revocation.
- Fail-closed behavior for new authentication and privileged admin mutations
  during store outages; documented degraded mode for existing sessions.
- Durable audit with retry/buffering for authentication events.

### 18.3 Resource Sustainability
- Short-lived access tokens reduce session-store lookups.
- Bounded session/revocation TTLs keep Redis small.
- Self-hosted MVP provider avoids extra stateful infrastructure and cost.

## 19. Key Trade-Offs and Decisions (Confirmed)

| # | Decision | Choice | Source |
| :--- | :--- | :--- | :--- |
| 1 | Identity provider | Self-hosted library-based (argon2id + JWT) in MVP; SSO Phase 2+ | This doc, `IAM-007` |
| 2 | Token strategy | Short-lived JWT access + opaque refresh with rotation | `IAM-006` |
| 3 | MFA | TOTP for privileged roles in MVP; WebAuthn Phase 2+ | `IAM-003` AC3 |
| 4 | Session store | Redis with AOF for sessions/epoch/revocation | This doc |
| 5 | RBAC model | Canonical roles only in MVP; deny-by-default | `IAM-004`, `MDR_Glossary` |
| 6 | Agent enrollment | Signed per-agent bearer tokens bound to tenant/device | `ADR-0010` |
| 7 | Tenant isolation | Application-level leading `tenant_id` keys; RLS later | `ADR-0011` |
| 8 | MSP delegation | Explicit, time-bounded, revocable grants | `IAM-005` |
| 9 | Password hashing | Argon2id | `SEC-008` |
| 10 | Enrollment expiry | 24h default, 7d max, configurable | `IAM-002` AC2 |
| 11 | Audit immutability | Append-only + hash chain | `DAT-007` |
| 12 | Revocation | Immediate via refresh revocation + session epoch | `IAM-006` AC6 |

## 20. Related Decisions (ADRs)

- `ADR-0010`: Signed per-agent bearer tokens (mTLS Phase 2+).
- `ADR-0011`: Application-level tenant isolation.
- `ADR-0012`: OCSF schema versioning, rollout and reprocessing.
- `ADR-0024`: Identity, session and token strategy. The
  decision is fixed in §5, §7, §11 and §19.

## 21. Phase 1 Interface Handoff for @mdr-contract

1. Tenant model, lifecycle states and `tenant_id` rules.
2. User schema and the canonical role-to-permission matrix (from the glossary
   catalogue).
3. Access JWT claim set (`sub`, `tenant_id`, `roles`, `delegation_id`,
   `session_epoch`, `iat`, `exp`, `jti`, `trace_id`).
4. Refresh-token record, rotation and revocation schema.
5. MFA enrollment/verification and recovery-code schemas.
6. Agent enrollment credential schema and registration/rotation flow.
7. MSP delegation grant schema.
8. Identity/access audit event schema and hash-chain fields.
9. Authentication, lockout and error response schemas.
10. Console API auth endpoints (login, MFA, refresh, logout, session revoke;
    tenant, user, role, delegation and enrollment management).
11. Golden fixtures for tenant lifecycle, auth, RBAC, delegation, enrollment,
    revocation and MFA scenarios.

## 22. Open Items

None blocking Gate 2. `ADR-0011` and `ADR-0012` are to be approved in the same
Gate 2 as this document. The canonical role catalogue is already approved in
`MDR_Glossary.md`. Enterprise SSO/SCIM, WebAuthn and custom per-tenant roles are
explicitly Phase 2+ deliverables. Numeric NFR baselines (lockout thresholds,
token/session values beyond `IAM-003`/`IAM-006`) remain configuration owned by
the product/security leads and do not change this design.

## 23. Gate 2 Status

This architecture is `APPROVED - ALL PHASES` with Gate 2 Approval recorded on 2026-11-18. Gate 2 is locked; `/contract` (Gate 3) is now unlocked.
