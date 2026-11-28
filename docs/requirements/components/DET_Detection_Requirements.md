## Detection (DET) Requirements 

### Detection Content Model (Canonical)

The platform uses one canonical five-stage detection content model:
Event Template (`DET-007`) → Pattern Map (`DET-008`) → Pattern Template (`DET-009`) →
Correlation Map (`COR-005`) → Correlation Template (`COR-006`), with the scenario catalog in `DET-010`.
`DET-001` to `DET-006` state capability outcomes and shall be realized only through those
stage requirements; where wording overlaps, the stage-specific requirement governs.

---

### **DET-001: Detection Content Application**
**Requirement:**
The system shall apply configured detection content to validated Gold events and identify suspicious activities.

**Acceptance Criteria:**
1. Detection content shall be applied only to Gold events that have passed Event Template validation.
2. The system shall support multiple event types and detection definitions.
3. Events that do not match any configured detection definition shall not interrupt processing.
4. The system shall maintain traceability between an incoming event and the detection content applied to it.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **DET-002: Pattern-Based Threat Detection**
**Requirement:**
The system shall evaluate validated Gold events against configured Pattern Template conditions to identify suspicious activities and potential security threats.

**Acceptance Criteria:**
1. The system shall support multiple Pattern Templates for different security scenarios.
2. The system shall evaluate relevant event attributes against configured conditions.
3. The system shall support identifying multiple suspicious activities from a single event.
4. Traceability requirements are defined in DET-001 and DET-005.
5. Detection coverage extensibility requirements are defined in DET-004.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **DET-003: Configurable Detection Conditions**
**Requirement:**
The system shall support configurable Pattern Template conditions to identify suspicious activities based on individual event attributes and combinations of conditions.

**Acceptance Criteria:**
1. The system shall support detection based on one or more event conditions.
2. The system shall support configurable condition evaluation requirements.
3. The system shall identify suspicious activity when the configured conditions are satisfied.
4. The system shall provide sufficient information to explain why a condition was satisfied.
5. Conditions shall be evaluated by Pattern Templates as defined in `DET-009`.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **DET-004: Detection Configuration Management**
**Requirement:**
The system shall support configurable and version-controlled detection definitions to allow detection logic to be maintained and extended without modifying application code.

**Acceptance Criteria:**
1. The system shall support maintaining detection definitions in the approved versioned configuration format.
2. The system shall maintain unique identifiers and versions for detection definitions.
3. The system shall validate detection configurations before they become active.
4. The system shall support controlled updates to detection configurations.
5. The system shall retain previous approved configurations for traceability and recovery.
6. Configuration changes shall not require application code modifications.
7. For the MVP, detection content shall be importable and exportable as versioned bundles through authorized interfaces.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **DET-005: Detection Result Generation**
**Requirement:**
The system shall generate structured detection results for identified suspicious activities, including severity and supporting evidence.

**Acceptance Criteria:**
1. The system shall generate a detection result when configured detection conditions identify suspicious activity.
2. The result shall identify the detected activity and associated security events.
3. The result shall include the assigned severity.
4. The result shall include supporting evidence for investigation.
5. The result shall maintain traceability to the detection definitions used.
6. The result shall be available for subsequent correlation, risk assessment and incident generation.
7. The same detection result contract shall be used whether the result originated from a single-event pattern or a multi-event correlation.
8. The result shall distinguish detection confidence from the risk score and from MITRE mapping confidence.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **DET-006: Security Threat Scenario Coverage**
**Requirement:**
The system shall support detection of common endpoint security threats across the defined MVP security scenarios.

**Acceptance Criteria:**
1. The system shall support detection of malware-related activities.
2. The system shall support detection of suspicious authentication and login activities.
3. The system shall support detection of user account and security group changes.
4. The system shall support detection of suspicious persistence-related activities.
5. The system shall support detection of weakened or disabled Windows Defender protection.
6. The system shall support detection of Windows Security log clearing.
7. Detection result generation requirements are defined in DET-005.

**Scope note:** Future release detection scenarios are defined separately in DET-011.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **DET-007: Event Template Validation**
**Requirement:**
The system shall validate incoming Gold event types and their required attributes using Event Templates, without performing routing or detection.

**Acceptance Criteria:**
1. An Event Template shall identify the event types it supports.
2. An Event Template shall define the required attributes for each supported event type.
3. The system shall validate Gold events against the applicable Event Template before detection.
4. Event Templates shall contain no routing or detection logic.
5. Invalid Event Templates shall be logged and ignored without interrupting processing.
6. Event Templates shall be versioned and changeable through configuration.
7. Traceability requirements are defined in DET-001.
8. Event Templates shall support explicitly identified unmapped events where detection content is configured to evaluate them.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **DET-008: Pattern Map Routing**
**Requirement:**
The system shall route validated event types to Pattern Templates only through configured Pattern Maps.

**Acceptance Criteria:**
1. A Pattern Map shall route validated event types only to the Pattern Templates it explicitly references.
2. Pattern Maps shall contain no detection evaluation logic.
3. Invalid, unsupported or conflicting Pattern Maps shall be rejected and recorded.
4. Pattern Maps shall be versioned and changeable through configuration.
5. Traceability requirements are defined in DET-001.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **DET-009: Pattern Template Evaluation**
**Requirement:**
The system shall evaluate stateless event-level conditions against the immutable Gold OCSF event and emit a direct detection, a correlation signal, or both.

**Acceptance Criteria:**
1. Pattern Templates shall evaluate only the current event and configured conditions.
2. Pattern Templates shall support multiple independent conditions and combinations of conditions.
3. A single event may satisfy more than one Pattern Template.
4. Pattern Template output shall identify whether it emitted a direct detection, a correlation signal, or both.
5. Pattern Templates shall operate independently of correlation availability.
6. Pattern Templates shall be versioned and changeable through configuration.
7. Traceability requirements are defined in DET-001.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **DET-010: MVP Detection Scenario Catalog**
**Requirement:**
The platform shall provide an approved detection scenario catalog covering the MVP use cases.

**Acceptance Criteria:**
1. The catalog shall cover malware, suspicious authentication, account and security-group changes, persistence, Defender protection changes and Security log clearing.
2. Each scenario shall have a unique identifier, version, severity and required event types.
3. Each scenario shall reference its Event Template, Pattern Template and, where applicable, Correlation Template.
4. Each scenario shall record its MITRE ATT&CK mapping and content ownership and lifecycle status.
5. Catalog content shall be validated before activation.
6. An invalid or unsupported scenario shall not prevent other scenarios from operating.
7. The catalog shall be traceable to the MVP use cases in the Product Requirements.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **DET-011: Future Detection Scenario Coverage**
**Requirement:**
The platform shall support detection of additional endpoint security scenarios in a future release.

**Acceptance Criteria:**
1. The future release shall support detection of unsigned or untrusted application installation activity.
2. The future release shall support detection of USB data transfer activity where telemetry supports it.
3. Each future scenario shall have a unique identifier, version, severity and required event types.
4. Each future scenario shall reference its applicable Event Template, Pattern Template and, where applicable, Correlation Template.
5. Future scenario content shall be validated before activation.
6. An invalid or unsupported future scenario shall not prevent other scenarios from operating.
7. Future scenario coverage shall be traceable to the applicable product requirements and use cases.

**Priority: P1**
**Release: Future**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---