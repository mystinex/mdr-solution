## Incident Builder (INC) Requirements
The Incident Builder component shall consolidate related security findings into actionable incidents, providing security analysts with the information needed to understand, prioritize, investigate and track potential threats.
MVP Scope: Windows 10 and Windows 11 endpoints only.

### **INC-001: Incident Creation and Grouping**
**Requirement:**
The system shall create incidents by grouping related detection results and correlated security activities to represent a potential security threat.

**Acceptance Criteria:**
1. The system shall support grouping related detection results into a single incident.
2. The system shall associate each incident with the relevant tenant and affected device.
3. The system shall support associating multiple related detection results with an incident.
4. The system shall avoid creating unnecessary duplicate incidents for the same ongoing security activity.
5. Each incident shall have a unique identifier.
6. The system shall maintain traceability between incidents and their contributing detection results.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **INC-002: Incident Information and Context**
**Requirement:**
The system shall provide sufficient security information and context within each incident to support investigation and response.

**Acceptance Criteria:**
1. Each incident shall include a summary describing the identified security activity.
2. Each incident shall identify the affected device and user, where available.
3. Each incident shall include relevant detection results and supporting evidence.
4. Each incident shall include the overall risk score and associated severity.
5. Each incident shall include relevant MITRE ATT&CK tactics and techniques, where available.
6. Each incident shall provide recommended investigation or response actions.
7. The incident shall distinguish confirmed evidence from inferred security context.
8. Missing information shall not prevent incident creation when sufficient evidence exists.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---


### **INC-003: Incident History and Audit Trail**
**Requirement:**
The system shall maintain an auditable history of incident changes and updates throughout the incident lifecycle.

**Acceptance Criteria:**
1. The system shall maintain a history of incident creation and subsequent updates.
2. The system shall record changes to incident risk scores and severity.
3. The system shall maintain a history of incident status changes.
4. The system shall record analyst actions and updates associated with an incident.
5. The system shall retain references to the evidence and detection results associated with the incident.
6. The system shall make incident history available for investigation and review.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **INC-004: Incident Lifecycle Management**
**Requirement:**
The system shall support managing incidents throughout their investigation and resolution lifecycle.

**Acceptance Criteria:**
1. The system shall support incident statuses representing new, open, investigating, resolved and closed states.
2. Authorized users shall be able to update incident status.
3. The system shall support recording investigation notes and resolution details.
4. The system shall identify the user responsible for incident updates.
5. The system shall preserve incident information and history when an incident is resolved or closed.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **INC-005: Incident Assignment and Collaboration**
**Requirement:**
The system shall support assigning incidents and recording analyst collaboration during investigation.

**Acceptance Criteria:**
1. Authorized users shall be able to assign or reassign an incident to a responsible user or team.
2. The system shall support investigation notes and comments on an incident.
3. Notes and comments shall record their author and timestamp.
4. The system shall record assignment changes in the incident history.
5. Assignment and collaboration shall be restricted to users authorized for the tenant.
**Priority: P1**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **INC-006: Investigation Outcome and False-Positive Handling**
**Requirement:**
The system shall support recording investigation outcomes, closure reasons and false-positive determinations, and shall support reopening an incident.

**Acceptance Criteria:**
1. Authorized users shall be able to record a resolution and a closure reason.
2. The system shall support marking an incident or finding as a false positive with the supporting rationale.
3. The system shall support reopening a resolved or closed incident.
4. Closure and reopening actions shall record the responsible user and timestamp.
5. False-positive determinations shall be retained for detection-quality tuning and auditing.
6. The system shall not delete or overwrite the original evidence when an incident is closed.
**Priority: P1**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **INC-007: Incident Query and Search**
**Requirement:**
The system shall support querying and navigating incidents efficiently within a tenant.

**Acceptance Criteria:**
1. Users shall be able to filter incidents by status, severity, risk score, device, user and time range.
2. Users shall be able to order incident results and access them in manageable subsets.
3. Users shall be able to search incident summaries and identifiers.
4. Query results shall be tenant-scoped and role-restricted.
5. Users shall be able to export incident results where authorized.
**Priority: P1**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **INC-008: Incident Severity Determination**
**Requirement:**
The system shall assign an incident severity from the overall risk assessment using configurable severity ranges.

**Acceptance Criteria:**
1. Incident severity shall be derived from defined, configurable risk-score ranges.
2. The severity mapping shall be versioned and recorded with the incident.
3. Severity changes shall be recorded in the incident history.
4. Severity shall be reported separately from the numeric risk score.
5. Authorized users shall be able to identify the severity mapping applied to an incident.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **INC-009: Retroactive MITRE Attribution**
**Requirement:**
The system shall allow authorized analysts to attach confirmed MITRE ATT&CK techniques to an incident during or after triage, keeping analyst-confirmed attribution separate from automated suggestions and recording an immutable audit entry.

**Acceptance Criteria:**
1. An incident shall expose analyst-confirmed MITRE ATT&CK techniques separately from automated enrichment-suggested techniques.
2. Authorized users shall be able to attach one or more confirmed techniques to an incident during or after triage.
3. Each retroactive attribution shall record the responsible user, timestamp and rationale.
4. Each retroactive attribution shall create an immutable audit entry; existing entries shall not be altered or deleted.
5. Analyst-confirmed techniques shall not modify the original detection findings, automated enrichment output or historical risk score.
6. Retroactive attribution shall be available for threat reporting and confirmed ATT&CK coverage.
7. An incident that was initially classified as non-MITRE shall retain its original classification history while reflecting the confirmed techniques.
8. Access to retroactive attribution shall be restricted to users authorized for the tenant and recorded in the audit trail.
**Priority: P1**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-25

---

