## Risk Scoring (RSK) Requirements
The Risk Scoring component shall evaluate the security significance of detected and correlated activities and assign a risk score to help prioritize potential threats.

### **RSK-001: Risk Score Calculation**
**Requirement:**
The system shall calculate an overall risk score ranging from 0 to 100 based on the security significance of detection results and correlated activities.

**Acceptance Criteria:**
1. The system shall generate a risk score within the range of 0 to 100.
2. The system shall consider relevant detection results and correlated activities when calculating risk.
3. The system shall support configurable scoring criteria.
4. The system shall reflect the severity and significance of identified security activities in the risk score.
5. The system shall provide a consistent risk score for equivalent inputs and scoring configurations.
6. The system shall make the risk score available for incident prioritization and investigation.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **RSK-002: Evidence Deduplication**
**Requirement:**
The system shall ensure that duplicate evidence does not unfairly increase the overall risk score.

**Acceptance Criteria:**
1. The system shall identify duplicate evidence contributing to a risk assessment.
2. The same evidence shall not be counted more than once within a risk assessment.
3. The system shall preserve references to the original evidence supporting the risk score.
4. The system shall ensure that distinct security activities are not incorrectly treated as duplicate evidence.
5. The system shall maintain traceability between the evidence considered and the resulting risk score.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **RSK-003: Risk Score Explanation**
**Requirement:**
The system shall provide an explanation of the factors contributing to an overall risk score to support security investigation and prioritization.

**Acceptance Criteria:**
1. The system shall identify the major factors contributing to the risk score.
2. The system shall provide the severity and relevant evidence associated with those factors.
3. The system shall make the scoring explanation available alongside the risk score.
4. The system shall maintain traceability between the scoring factors, supporting evidence and calculated score.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **RSK-004: Confidence Separation**
**Requirement:**
The system shall keep detection confidence, MITRE ATT&CK mapping confidence and the overall risk score as distinct, separately reported concepts.

**Acceptance Criteria:**
1. Detection confidence, ATT&CK mapping confidence and risk score shall be reported as separate values.
2. The risk score shall not be presented as a substitute for detection or mapping confidence.
3. Confidence values shall be derived from defined, deterministic inputs and shall be traceable to those inputs.
4. Unsupported AI hypotheses shall not increase detection confidence, mapping confidence or risk score.
5. The system shall indicate when a confidence value cannot be determined.
6. Authorized users shall be able to distinguish the three concepts.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **RSK-005: Scoring Configuration Governance**
**Requirement:**
Risk scoring configuration shall be versioned, validated, deterministic and auditable.

**Acceptance Criteria:**
1. Each risk score shall record the scoring configuration version used.
2. Equivalent inputs and an equivalent scoring configuration shall produce the same risk score.
3. Scoring configuration changes shall be validated before activation.
4. Previous approved scoring configurations shall be retained for traceability.
5. Scoring configuration changes shall be recorded in the audit trail.
6. The risk score explanation shall reference the scoring configuration version.
7. Tenant-specific scoring overrides, where permitted, shall not affect other tenants.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **RSK-006: Non-MITRE Finding Scoring**
**Requirement:**
Risk scoring of findings classified as non-MITRE shall be derived from deterministic detection evidence and configured scoring inputs, independent of the non-MITRE classification.

**Acceptance Criteria:**
1. The presence or absence of a MITRE mapping shall not by itself increase or decrease a finding's risk score.
2. Any MITRE-related scoring factor shall be bounded, configurable and explained in the scoring factors.
3. Non-MITRE classified findings shall still receive a deterministic risk score from their detection evidence.
4. Unsupported hypotheses shall not influence the risk score of non-MITRE findings.
5. The classification category shall be recorded alongside the risk score for traceability.
6. The classification category, scoring configuration version and contributing evidence shall be retained in the immutable audit record for the score.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-25

---