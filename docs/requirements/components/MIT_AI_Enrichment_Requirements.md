## MITRE ATT&CK Explanation (MIT) Requirements
The MITRE ATT&CK Explanation component shall provide security context for detected activities by associating relevant MITRE ATT&CK techniques and explaining why an activity may be suspicious based on available evidence.


### **MIT-001: MITRE ATT&CK Technique Mapping**
**Requirement:**
The system shall associate detected security activities with relevant MITRE ATT&CK tactics and techniques to provide standardized threat context.

**Acceptance Criteria:**
1. The system shall support mapping detection results to relevant MITRE ATT&CK techniques.
2. The system shall identify the associated ATT&CK tactic when applicable.
3. The system shall support multiple technique mappings for a detection when justified by the available evidence.
4. The system shall indicate when a detection cannot be reliably mapped to an ATT&CK technique.
5. The system shall maintain traceability between detection results and their associated ATT&CK mappings.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **MIT-002: Evidence-Based Threat Explanation**
**Requirement:**
The system shall provide explanations of detected suspicious activities based on actual detection evidence and relevant security context.

**Acceptance Criteria:**
1. The system shall explain why an activity was identified as suspicious.
2. Explanations shall be supported by available detection evidence.
3. The system shall distinguish observed facts from inferred threat context.
4. The system shall not present unsupported assumptions or unverified information as confirmed security findings.
5. The system shall identify when available evidence is insufficient to provide a reliable explanation.
6. The explanation shall reference relevant detection results and supporting evidence.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **MIT-003: MITRE ATT&CK Data Version Management**
**Requirement:**
The system shall maintain the MITRE ATT&CK data version used for technique mapping and threat explanations to ensure traceability and consistency.

**Acceptance Criteria:**
1. The system shall maintain an identifiable version of the MITRE ATT&CK knowledge base.
2. The system shall associate the ATT&CK data version with each generated mapping and explanation.
3. The system shall support controlled updates to the ATT&CK knowledge base.
4. The system shall preserve the version information used for previously generated mappings and explanations.
5. The system shall support identifying the ATT&CK data version used during investigation and review.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---


### **MIT-004: Non-Blocking Enrichment**
**Requirement:**
MITRE and AI-assisted enrichment shall be optional and non-blocking, so detection, correlation, risk scoring and incident creation proceed when enrichment is unavailable.

**Acceptance Criteria:**
1. An enrichment failure, timeout or unavailability shall not block detection, risk scoring or incident creation.
2. Enrichment shall operate within a defined timeout.
3. When enrichment is unavailable, the finding or incident shall be created with an explicit enrichment status of unavailable.
4. Enrichment retries, if performed, shall be idempotent and shall not duplicate enrichment content.
5. Degraded enrichment shall be observable to authorized operators.
6. AI-generated content shall never be the authoritative source for detection, severity or risk score.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **MIT-005: Evidence-Grounded Explanation**
**Requirement:**
Enrichment output shall distinguish confirmed observations, evidence-supported interpretations, hypotheses and missing evidence, with traceable citations.

**Acceptance Criteria:**
1. Output shall separate confirmed_observations, evidence_supported_interpretations, hypotheses and missing_evidence.
2. Each interpretation or hypothesis shall cite the detection evidence or ATT&CK reference supporting it.
3. The system shall not present an unsupported hypothesis as a confirmed observation.
4. When evidence is insufficient, the output shall state that explicitly.
5. Citations shall reference the evidence, the detection content version and the ATT&CK data version.
6. Enrichment output shall be traceable to the finding or incident it explains.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **MIT-006: AI Provider and Prompt Safety**
**Requirement:**
AI-assisted analysis shall be provider-independent, treat telemetry and retrieved content as untrusted input, and enforce tenant isolation, safety and cost bounds.

**Acceptance Criteria:**
1. The AI provider and model shall be configurable without changing detection, correlation, scoring or incident logic.
2. Telemetry, command lines, scripts and retrieved documents shall be treated as untrusted and shall not be able to alter system instructions or execute actions.
3. Retrieval and generation shall be restricted to the requesting tenant's data.
4. Sensitive data and secrets shall be minimized or excluded from prompts.
5. Generation shall use a default 5-second timeout and 4,000-token budget per enrichment, configurable within approved bounds.
6. When the AI provider is unavailable or exceeds its budget, the system shall degrade without blocking deterministic processing.
7. The model, provider and prompt version used for each enrichment output shall be recorded.
**Priority: P1**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **MIT-007: Non-MITRE Classification**
**Requirement:**
The system shall explicitly classify findings that cannot be reliably mapped to a MITRE ATT&CK technique with an approved non-MITRE category, and shall exclude non-MITRE activity from ATT&CK coverage metrics.

**Acceptance Criteria:**
1. Each detection finding shall carry a classification category that identifies whether it is MITRE-mapped (`mitre_attack`) or non-MITRE.
2. A finding with no automated ATT&CK technique match shall receive an explicit non-MITRE category and shall not be left unclassified.
3. Non-MITRE findings shall be assigned one of the approved operational categories: `policy_violation`, `health`, `operational` or `anomaly`.
4. The classification category and the reason for its assignment shall be traceable to the finding.
5. ATT&CK coverage reporting and dashboards shall exclude non-MITRE activity so operational noise does not inflate attack-coverage metrics.
6. The classification category shall be available to risk scoring and the Incident Builder.
7. When an initially non-MITRE finding later becomes part of a confirmed malicious incident, the original automated classification shall be preserved in history while analyst-confirmed techniques are recorded as defined in `INC-009`.
8. The classification assignment and any subsequent change shall be recorded in the immutable audit trail.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-25
