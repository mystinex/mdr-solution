## Analyst Console (UI) Requirements

The Analyst Console shall provide a centralized interface for monitoring endpoint agents, reviewing security incidents, managing investigations and administering tenant environments

### **UI-001: Agent and Device Visibility**
**Requirement:**
The console shall provide visibility into registered agents, their connection status and associated device profiles.

**Acceptance Criteria:**
1. Users shall be able to view agents registered under their authorized tenant.
2. Users shall be able to view agent connection status and last-seen information.
3. Users shall be able to view associated device profiles and device information.
4. Users shall be able to view individual agent and device details.
5. Users shall be able to view agent operational health.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **UI-002: Incident Visibility and Investigation**
**Requirement:**
The console shall provide visibility into current and historical security incidents and support incident investigation.

**Acceptance Criteria:**
1. Users shall be able to view newly generated and ongoing incidents.
2. Users shall be able to view historical incidents.
3. Users shall be able to view incident summary, severity and risk score.
4. Users shall be able to view affected devices, users and supporting evidence.
5. Users shall be able to view relevant MITRE ATT&CK context and recommended next steps, where available.
6. Authorized analysts shall be able to review incident details and investigation history.
7. Users shall be able to identify incidents based on status and severity.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **UI-003: User Authentication and Access Control**
**Requirement:**
The console shall provide secure user authentication and role-based access to authorized tenant information and administrative capabilities.

**Acceptance Criteria:**
1. Users shall be required to authenticate before accessing protected console functionality.
2. The system shall support the canonical roles defined in the glossary: platform administrator, MSP administrator, tenant administrator, SOC analyst, read-only analyst and detection-content administrator.
3. Users shall have access only to functionality permitted by their assigned roles.
4. Tenant users shall be restricted to their authorized tenant information and resources.
5. Platform and MSP administrators shall have cross-tenant access only for tenants explicitly authorized for them.
6. Unauthorized access to restricted information and operations shall be prevented.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **UI-004: Tenant and Administrative Management**
**Requirement:**
The console shall provide platform and MSP administrators with visibility and management capabilities for the tenants explicitly authorized to them.

**Acceptance Criteria:**
1. Authorized administrators shall be able to view the tenants they are authorized to administer.
2. Agent and device visibility requirements are defined in UI-001.
3. Incident visibility requirements are defined in UI-002.
4. Operational action request requirements are defined in UI-005.
5. Administrative activities shall be traceable for audit and review.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **UI-005: Agent Operational Management**
**Requirement:**
The console shall allow authorized users to request supported operational actions on registered agents.

**Acceptance Criteria:**
1. Authorized users shall be able to request agent health and status information.
2. Authorized users shall be able to request agent diagnostics.
3. Authorized users shall be able to request agent policy updates.
4. Users shall be able to view the status and results of requested operations.
5. Role and tenant access restrictions are defined in UI-003.
6. The system shall maintain a history of requested operations and their outcomes.
7. Security remediation and unrestricted remote endpoint execution shall not be supported.

**Priority: P1**
**Release: Future**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **UI-006: Audit, Notification and Content Operations View**
**Requirement:**
The console shall let authorized users review audit history, notification delivery status and detection-content status.

**Acceptance Criteria:**
1. Authorized users shall be able to view incident audit history and analyst actions.
2. Authorized users shall be able to view notification delivery status by incident and channel.
3. Authorized users shall be able to view detection-content identifiers, versions and lifecycle status.
4. Detection-content validation and activation results shall be visible to content administrators.
5. Tenant scope and role restrictions are defined in UI-003.
6. For the MVP, authorized content administrators shall be able to import and export detection content bundles.
**Priority: P1**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **UI-007: Incident Workflow Actions**
**Requirement:**
The console shall let authorized analysts perform the incident lifecycle actions defined in INC-004 to INC-008.

**Acceptance Criteria:**
1. Authorized analysts shall be able to update incident status.
2. Authorized analysts shall be able to assign incidents and add investigation notes.
3. Authorized analysts shall be able to record resolution, closure reasons and false-positive determinations.
4. Authorized analysts shall be able to reopen an incident where their role permits.
5. All workflow actions shall be recorded in the incident audit history.
6. Role and tenant access restrictions are defined in UI-003.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **UI-008: Notification Preference Management**
**Requirement:**
The console shall let authorized users manage notification channels, recipients and severity-based preferences for their tenant.

**Acceptance Criteria:**
1. Authorized users shall be able to enable or disable supported notification channels.
2. Authorized users shall be able to manage recipients and severity-based preferences.
3. Authorized users shall be able to send a test notification.
4. Tenant scope and role restrictions are defined in UI-003.
5. Changes shall be recorded in the audit trail.
**Priority: P1**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---