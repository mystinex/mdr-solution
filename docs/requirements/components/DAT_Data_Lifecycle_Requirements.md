## Data Lifecycle (DAT) Requirements

The platform shall classify, retain, protect, export and delete telemetry and security data
according to tenant policy, audit obligations and privacy constraints.

Implementation choices — storage engines, partition strategy, archive format and deletion
mechanism — are design decisions and are not specified here.

### **DAT-001: Data Classification and Handling**
**Requirement:**
The platform shall classify the data it stores and apply handling rules appropriate to each class.

**Acceptance Criteria:**
1. The platform shall distinguish raw source telemetry, Silver transport payloads, Gold normalized events, detections, incidents, enrichment output, audit records, operational telemetry and credentials.
2. Sensitive fields carried in telemetry, including command lines, paths, registry values, scripts, usernames and hostnames, shall be identified.
3. Access to each data class shall be role-restricted and tenant-scoped.
4. Secrets and credentials shall not be stored in telemetry or exposed to unauthorized users.
5. Classification and handling rules shall be documented and reviewable.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **DAT-002: Per-Layer Retention**
**Requirement:**
Retention periods shall be configurable per data layer and enforced automatically.

**Acceptance Criteria:**
1. Default retention shall be: raw and Silver payloads 7 days; Gold events 30 days; detection results 180 days; incidents 180 days; audit records 365 days; operational telemetry 30 days.
2. Authorized tenant administrators shall be able to adjust retention within approved bounds: raw and Silver 1-30 days; Gold 7-90 days; detections and incidents 90-730 days; audit 365-2555 days; operational telemetry 7-90 days.
3. Expired data shall be deleted or archived according to policy.
4. Retention changes shall be recorded in the audit trail.
5. Records subject to legal hold shall be exempt from deletion.
6. Incident and audit retention shall satisfy the defined audit obligation.
7. Retention metadata shall remain available to explain what was retained or deleted.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **DAT-003: Tenant Offboarding, Export and Deletion**
**Requirement:**
A tenant's data shall be exportable on request and deleted on offboarding within 30 days, with any backup copies expired within 90 days.

**Acceptance Criteria:**
1. Authorized users shall be able to request a tenant data export.
2. Export shall cover incidents, findings, audit records and configured telemetry classes.
3. Offboarding shall delete tenant data across all stores within the defined deletion period.
4. Deletion shall be confirmed and recorded in the audit trail.
5. Backup and archive deletion requirements are defined in DAT-002 and DAT-005.
6. Legal-hold obligations shall take precedence over deletion and shall be recorded.
7. Residual data shall not be accessible to any other tenant.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **DAT-004: Privacy Minimization and Redaction**
**Requirement:**
The platform shall minimize personal and sensitive data in telemetry, enrichment, logs and console views.

**Acceptance Criteria:**
1. Sensitive values shall be masked or redacted where full values are not required for investigation.
2. Redaction shall apply consistently to console views, exports and operational telemetry.
3. Prompt input for AI-assisted enrichment shall exclude secrets and minimize personal data.
4. Redaction rules shall be configurable and auditable.
5. Redaction shall preserve enough context for evidence traceability.
6. A data subject request process shall be defined for the production release.
**Priority: P0**
**Release: MVP (minimization and redaction); Production (data subject requests)**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **DAT-005: Archive, Backup Integrity and Restore**
**Requirement:**
Archived and backed-up data shall remain encrypted, integrity-verifiable and restorable within defined objectives.

**Acceptance Criteria:**
1. Archived and backed-up data shall be encrypted at rest.
2. Integrity shall be verifiable on restore.
3. Restore shall preserve tenant isolation and audit integrity.
4. Restore shall be tested before MVP acceptance.
5. Archive and backup access shall be role-restricted and audited.
6. For the MVP, archives and backups may reside on the local filesystem, provided they remain encrypted at rest and integrity-verifiable.
7. For the MVP, local archive and backup storage shall be subject to configured disk budgets and retention limits.
**Priority: P1**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **DAT-006: Data Residency and Portability (Production)**
**Requirement:**
The production release shall store tenant data in the tenant's configured region and support portable export.

**Acceptance Criteria:**
1. Tenants shall be assignable to an approved data region.
2. Tenant data shall not be replicated outside the configured region without explicit authorization.
3. Export shall use a documented portable format.
4. Region assignment changes shall be recorded in the audit trail.
5. Residency compliance shall be evidenced to authorized auditors.
**Priority: P1**
**Release: Production**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **DAT-007: Audit Record Immutability**
**Requirement:**
Security and administrative audit records shall be immutable and tamper-evident.

**Acceptance Criteria:**
1. Audit records shall be append-only.
2. Attempts to modify or delete an audit record shall be prevented and recorded.
3. Audit integrity shall be verifiable.
4. Audit access shall be role-restricted and itself audited.
5. Audit retention requirements are defined in DAT-002.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---
