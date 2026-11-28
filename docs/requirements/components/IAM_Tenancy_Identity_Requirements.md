## Tenancy and Identity (IAM) Requirements

The platform shall isolate tenant data and control who and what can access the platform, the
console, the API and endpoint enrollment.

Implementation choices — identity provider, token format, hashing algorithm, session store and
secret store — are design decisions and are not specified here.

### **IAM-001: Tenant Provisioning and Lifecycle**
**Requirement:**
The platform shall support creating, suspending, reactivating and offboarding tenants while preserving isolation.

**Acceptance Criteria:**
1. Each tenant shall have a unique, immutable tenant identifier.
2. Authorized platform administrators shall be able to provision a tenant and its initial administrator.
3. Suspension shall block tenant access while preserving tenant data per the retention policy.
4. Reactivation shall restore access to retained data.
5. Offboarding shall be performed per DAT-003.
6. Tenant lifecycle audit requirements are defined in IAM-008.
7. No tenant lifecycle action shall expose one tenant's data to another tenant.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **IAM-002: Agent Enrollment Credential Lifecycle**
**Requirement:**
Agent enrollment credentials shall be scoped, time-bounded, single-use and revocable.

**Acceptance Criteria:**
1. Enrollment credentials shall be tenant-scoped.
2. Enrollment credentials shall expire 24 hours after issuance by default, within a configurable maximum of 7 days.
3. A single-use credential shall not enroll more than one agent.
4. Authorized users shall be able to revoke an unused or suspect credential.
5. Invalid, expired, revoked or reused credentials shall be rejected and recorded.
6. The agent's resulting identity shall be bound to its tenant, agent and device identifiers.
7. Credential issuance and revocation audit requirements are defined in IAM-008.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **IAM-003: User Authentication**
**Requirement:**
Console and API users shall authenticate with a unique identity and strong credential controls.

**Acceptance Criteria:**
1. Each user shall have a unique identity within the platform.
2. Authentication failures shall be rate-limited and lockout-protected.
3. Multi-factor authentication shall be required for privileged roles.
4. Sessions shall expire after 30 minutes of inactivity and after a maximum lifetime of 12 hours.
5. Credential storage and transmission requirements are defined in IAM-006.
6. Password or credential reset shall require identity verification and shall invalidate prior sessions.
7. Successful and failed authentication attempts shall be recorded in the audit trail.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **IAM-004: Roles and Least Privilege**
**Requirement:**
Access shall be governed by defined roles with least privilege and deny-by-default authorization.

**Acceptance Criteria:**
1. The platform shall define the canonical roles in the glossary: platform administrator, MSP administrator, tenant administrator, SOC analyst, read-only analyst and detection-content administrator.
2. Permissions shall be denied unless explicitly granted to the caller's role.
3. Role assignment and permission changes shall be restricted to authorized administrators.
4. Role and permission change audit requirements are defined in IAM-008.
5. Tenant administrators shall not grant permissions outside their tenant.
6. Detection-content activation shall require a role separate from read-only analysis.
7. Role definitions shall support adding a role without changing detection, scoring or incident logic.
8. Platform and MSP administrators shall access only tenants explicitly authorized for them.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **IAM-005: Managed Service Provider and Delegated Access**
**Requirement:**
Managed service provider (MSP) personnel shall access customer tenants only through explicit, auditable delegation.

**Acceptance Criteria:**
1. MSP users shall access only the tenants explicitly assigned to them.
2. Delegation shall be time-bounded and revocable.
3. Delegated actions shall record the acting user, the tenant and the delegation basis.
4. Customer tenant administrators shall be able to view delegated-access activity for their tenant.
5. Delegation shall not create implicit access to other tenants.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **IAM-006: Session, Token and Service Credential Management**
**Requirement:**
Sessions, tokens and service credentials shall have defined lifetimes, rotation and revocation.

**Acceptance Criteria:**
1. Sessions and tokens shall expire.
2. Authorized users shall be able to revoke sessions and service credentials.
3. Service credentials shall support rotation without service interruption.
4. Credentials shall be stored and transmitted only through protected mechanisms.
5. Credentials and secrets shall not appear in logs, errors or telemetry.
6. A permissions change or user deactivation shall invalidate affected sessions.
**Priority: P1**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **IAM-007: Identity Federation and Automated Provisioning (Future)**
**Requirement:**
The production release shall support enterprise identity federation and automated user lifecycle management.

**Acceptance Criteria:**
1. The platform shall support standard enterprise single sign-on.
2. Users and groups shall be provisionable and de-provisionable from an enterprise directory.
3. Directory groups shall map to platform roles.
4. De-provisioning shall promptly revoke access and sessions.
5. Federated authentication and provisioning changes shall be audited.
**Priority: P1**
**Release: Production**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **IAM-008: Identity and Access Auditing**
**Requirement:**
Authentication, authorization and administrative identity events shall be recorded in an immutable audit trail.

**Acceptance Criteria:**
1. Logins, failed logins, logouts, lockouts and session revocations shall be recorded.
2. Role, permission, delegation, tenant and credential changes shall be recorded.
3. Audit records shall identify the actor, action, target, timestamp and tenant.
4. Audit record immutability and access restriction requirements are defined in DAT-007.
5. Authorized administrators shall be able to review identity and access events.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---
