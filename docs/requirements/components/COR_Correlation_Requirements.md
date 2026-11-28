## Correlation (COR) Requirements

### **COR-001: Detection Correlation**
**Requirement:**
The system shall identify relationships between detection results associated with the same tenant and related security entities within a defined time window.

**Acceptance Criteria:**
1. The system shall support correlating multiple related detection results.
2. The system shall consider the tenant, device, account, source and occurrence time when identifying related detections.
3. The system shall support any additional correlation entity defined by the applicable correlation template.
4. The system shall support cross-device correlation when configured entities match and the correlation template permits it.
5. The system shall support configurable correlation time windows.
6. The system shall maintain traceability between correlated detections and their associated security events.
7. The system shall ensure tenant data isolation during correlation.
8. The correlated detections shall be available for further risk assessment and incident generation.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **COR-002: Correlation Rule Support**
**Requirement:**
The system shall support configurable correlation rules to identify suspicious activities based on sequences and thresholds of related detection results.

**Acceptance Criteria:**
1. The system shall support identifying suspicious activities based on defined sequences of detection results.
2. The system shall support identifying suspicious activities based on configured thresholds of related detection results.
3. The system shall support correlation rules with defined time constraints.
4. The system shall identify when configured correlation conditions are satisfied.
5. The system shall maintain traceability to the detection results contributing to a correlation.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **COR-003: Correlation State Management**
**Requirement:**
The system shall maintain correlation state to support continuity and reliability of ongoing correlation activities.

**Acceptance Criteria:**
1. The system shall maintain the state of ongoing correlation activities.
2. The system shall preserve correlation state across service interruptions and restarts.
3. The system shall ensure continuity of ongoing correlation activities after service recovery.
4. The system shall prevent duplicate detection results from incorrectly affecting correlation outcomes.
5. The system shall maintain traceability of correlation state and associated detection results.
6. The system shall support completion and expiration of correlation activities.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **COR-004: Correlation Result Generation**
**Requirement:**
The system shall generate structured correlation results when related detection activities satisfy configured correlation conditions.

**Acceptance Criteria:**
1. The system shall generate a correlation result for satisfied correlation conditions.
2. The result shall identify the related detection activities.
3. The result shall include the associated tenant and the entities that participated in the correlation.
4. The result shall include the relevant time period and supporting evidence.
5. The result shall be available for subsequent risk assessment and incident generation.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **COR-005: Correlation Map Routing**
**Requirement:**
The system shall route pattern matches to Correlation Templates only through configured Correlation Maps.

**Acceptance Criteria:**
1. A Correlation Map shall identify the pattern matches eligible for correlation.
2. A Correlation Map shall route eligible matches only to the Correlation Templates it explicitly references.
3. Correlation Maps shall contain no detection or correlation evaluation logic.
4. Invalid, unsupported or conflicting Correlation Maps shall be rejected and recorded.
5. Correlation Maps shall be versioned and changeable through configuration.
6. The system shall maintain traceability between pattern matches and the Correlation Templates they were routed to.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **COR-006: Correlation Template Evaluation**
**Requirement:**
The system shall evaluate stateful multi-event correlation rules covering sequence, threshold, time-window, ordering, duplicate and clock-drift conditions.

**Acceptance Criteria:**
1. The system shall support sequence-based correlation conditions.
2. The system shall support threshold-based correlation conditions within a configured time window.
3. The system shall support ordered and unordered sequence evaluation as defined by the template.
4. The system shall evaluate correlation windows and ordering using event occurrence time rather than event arrival time.
5. The system shall apply configurable clock-drift tolerance when correlating endpoint timestamps.
6. The system shall prevent duplicate or replayed matches from being counted more than once within a correlation activity.
7. The system shall emit a correlation result once per satisfied correlation activity and shall not duplicate results for the same inputs.
8. Correlation state shall expire or complete according to the configured template window and retention/completion policy.
9. Correlation Templates shall be independent of pattern evaluation and shall operate on the correlation signals and matches routed to them.
10. The system shall retain correlation state beyond the correlation window for a configurable late-event allowance to accommodate delayed event delivery.
11. The system shall process relevant late-arriving pattern match signals while correlation state remains eligible.
12. The system shall not silently modify an expired or completed correlation activity.
**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---