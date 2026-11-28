## Platform API (API) Requirements

The Platform API shall expose the authenticated, tenant-scoped operations required by the
Analyst Console and authorized integrations, without permitting access outside the caller's
permissions or tenant scope.

Implementation choices — protocol, framework, gateway, session mechanism and schema format —
are design decisions and are not specified here.

### **API-001: Authentication, Authorization and Tenant Scoping**
**Requirement:**
Every business API request shall be authenticated, authorized and scoped to the caller's tenant.

**Acceptance Criteria:**
1. Unauthenticated requests shall be rejected.
2. Access shall be authorized by the caller's assigned role and permissions.
3. Tenant scope shall be derived from the authenticated identity, not from client-supplied tenant input.
4. Cross-tenant access attempts shall be rejected and recorded.
5. Platform-level administrative access shall require an explicitly granted scope.
6. Expired or revoked credentials shall be rejected.
7. API access audit requirements are defined in IAM-008.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **API-002: Incident Read API**
**Requirement:**
The API shall expose incident list and detail data required for investigation.

**Acceptance Criteria:**
1. Callers shall be able to list incidents with filtering by status, severity, risk, device, user and time range.
2. Callers shall be able to sort and paginate incident results.
3. Incident detail shall include contributing findings, evidence references, risk score and explanation, MITRE context, enrichment status and audit history.
4. Tenant scope and role restrictions are defined in API-001.
5. Incident and event timestamps shall be returned in UTC.
6. Identifiers returned shall be stable and usable in follow-up requests.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **API-003: Incident Update API**
**Requirement:**
Authorized callers shall be able to perform supported incident lifecycle actions through the API.

**Acceptance Criteria:**
1. Authorized callers shall be able to update status, assignment, notes, resolution, closure reason, false-positive determination and reopen state.
2. The API shall validate status transitions and reject invalid transitions.
3. Update audit requirements are defined in IAM-008.
4. Updates shall be recorded in the incident audit history.
5. Mutating requests shall support idempotent retry and conflict detection.
6. Role and tenant scope restrictions are defined in API-001.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **API-004: Agent and Device API**
**Requirement:**
The API shall expose registered agents, device profiles and connectivity status, with operational actions in a future release.

**Acceptance Criteria:**
1. Callers shall be able to list and view agents and devices within their tenant scope.
2. Agent views shall include connectivity status, last-seen time, health and active policy version.
3. The future release shall support requesting operational actions with a unique request identifier.
4. The future release shall support retrieving action status and outcomes.
5. Tenant scope and role restrictions are defined in API-001.
6. Security remediation actions shall not be supported.
**Priority: P1**
**Release: MVP (agent/device read); Future (operational actions)**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **API-005: Real-Time State Updates**
**Requirement:**
The API shall deliver incident and agent state changes to authorized console sessions without requiring manual refresh.

**Acceptance Criteria:**
1. New and updated incidents shall be delivered to authorized sessions within 2 seconds at the 95th percentile.
2. Agent connectivity and health changes shall be delivered within 10 seconds at the 95th percentile.
3. Delivered changes shall be scoped to the recipient's tenant and permissions.
4. A reconnecting client shall be able to catch up on changes missed while disconnected.
5. Real-time delivery failures shall not block incident or agent processing.
6. Session and permission revocation requirements are defined in IAM-006.
**Priority: P1**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **API-006: Contract, Versioning and Error Handling**
**Requirement:**
APIs shall be versioned, documented and backward-compatible, with a consistent error model.

**Acceptance Criteria:**
1. Each API shall expose an explicit version.
2. Additive changes shall not break existing consumers.
3. Breaking changes shall require a new version and a documented deprecation period.
4. Errors shall return a stable code, a human-readable message and a trace identifier.
5. Pagination, filtering and sorting conventions shall be consistent across endpoints.
6. A machine-readable API specification shall be maintained as part of the contract.
7. API timestamps shall use UTC.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **API-007: Rate Limiting and Tenant Quotas**
**Requirement:**
The API shall enforce configurable rate limits and quotas so one caller or tenant cannot degrade service for others.

**Acceptance Criteria:**
1. Default limits shall be 600 requests/minute per user and 6,000 requests/minute per tenant, configurable per tenant and per user or service identity.
2. Rejected requests shall return an explicit rate-limit response with retry guidance.
3. Quota and rate-limit events shall be recorded and observable to administrators.
4. Enforcement shall not permit one tenant to affect another tenant's API availability.
**Priority: P1**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **API-008: Idempotency and Concurrency**
**Requirement:**
Mutating API requests shall be safe to retry and shall detect conflicting concurrent updates.

**Acceptance Criteria:**
1. Mutating requests shall accept a caller-supplied idempotency key.
2. A retried request with the same key shall return the original outcome without repeating the side effect.
3. Conflicting updates shall be detected and reported rather than silently overwritten.
4. Idempotency and conflict outcomes shall be recorded in the audit trail.
**Priority: P1**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **API-009: Detection Content API**
**Requirement:**
The API shall expose detection content for authorized review, validation, activation and rollback.

**Acceptance Criteria:**
1. Authorized callers shall be able to list content with identifiers, versions and lifecycle status.
2. Authorized callers shall be able to validate content before activation.
3. Activation and rollback shall require an authorized role; audit requirements are defined in IAM-008.
4. Content activation requirements are defined in DET-004.
5. Content changes shall not affect other tenants unless explicitly scoped.
6. Invalid content shall be rejected with a validation reason.
7. For the MVP, authorized callers shall be able to import and export detection content bundles.
**Priority: P1**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---
