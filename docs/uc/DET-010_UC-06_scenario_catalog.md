# DET-010 Detection Scenario Catalog: UC-06 Windows Security Log Tampering

**Document purpose:** Defines the MVP detection scenarios for UC-06. It is the input for the contract phase (Event Template, Pattern Template and Correlation Template definitions).
**Status:** APPROVED - PHASE 1 MVP (2026-11-28). Detection content owner sign-off recorded (B-1); previously *proposed* values are approved for Phase 1 MVP.
**Release:** MVP | **Priority:** P0 | **Platform:** Windows 10 and 11 | **Source:** Windows Security audit events

---

## 1. Context

### 1.1 What UC-06 needs
Identify attempts to clear the Windows Security log, which could remove evidence of suspicious activity (UC-06 objective).

### 1.2 Single-event and multi-event scenarios
| Type | Meaning | Handled by |
|---|---|---|
| Single-event | One event is enough to raise a detection. | Pattern Template (DET-009) |
| Multi-event | Several related events, together, raise a detection (sequence or threshold within a time window). | Correlation Template (COR-006), fed by Pattern Template signals |

### 1.3 Source events (reference only)
Event IDs are source references. Field names and schema mappings belong to Gate 3.

| Event ID | Meaning |
|---|---|
| 1102 | The audit log was cleared |

### 1.4 Rules that apply to every scenario
- A cleared Security log is handled as an immediate, high-priority (P0) detection. It is not delayed by ordinary noncritical event processing.
- A delayed event keeps its original occurrence time and is still processed as high priority.
- If the initiating account is not available, the detection is still raised with the available evidence.
- Each detection includes the affected device, initiating account and event timestamp where available.
- Each repeated clearing is kept as its own occurrence. Related occurrences are associated.
- The detection is available immediately for incident generation and notification.
- Events from different tenants are never associated (COR-001).
- Correlation windows use event occurrence time (COR-006). Duplicate events are counted once.
- Every detection links back to the original events.

---

## 2. Severity approach

Severity is decided from two questions:

- **Impact:** how bad is it for the endpoint and tenant if this activity is real?
- **Threat level:** how likely is it that the activity is hostile?

| Impact \ Threat | Low | Medium | High |
|---|---|---|---|
| **High** | Medium | High | Critical |
| **Medium** | Low | Medium | High |
| **Low** | Low | Low | Medium |

Levels: **Critical, High, Medium, Low.**

---

## 3. Scenario catalog

### 3.1 Single-event scenarios

| ID | Ver | Scenario | Event IDs | Condition (proposed) | Impact | Threat | Severity | Reasoning |
|---|---|---|---|---|---|---|---|---|
| DET-S-044 | 1.0 | Security log cleared | 1102 | Any occurrence | High | High | **Critical** | Evidence is destroyed, and clearing the log is rarely routine. Configured as P0. |

### 3.2 Multi-event scenarios

| ID | Ver | Scenario | Events involved | Condition (proposed) | Impact | Threat | Severity | Reasoning |
|---|---|---|---|---|---|---|---|---|
| DET-S-045 | 1.0 | Security log cleared repeatedly | 1102 (repeated) | 2 or more on one device within 24 hours | High | High | **Critical** | Repeated clearing suggests ongoing activity being hidden. |
| DET-S-046 | 1.0 | Security log cleared on several devices | 1102 (repeated) | 2 or more devices of one tenant within 24 hours | High | High | **Critical** | Points to a wider intrusion or a scripted cleanup. |
| DET-S-047 | 1.0 | Security log cleared after another serious detection | A High or Critical detection, then 1102 | Same device, within 1 hour | High | High | **Critical** | Clearing logs right after suspicious activity suggests covering tracks. |

The window and threshold numbers are *proposed* defaults. They are configurable, and the owner confirms them.

---

## 4. Template references (proposed identifiers)

| Template | Identifier | Covers |
|---|---|---|
| Event Template | ET-SEC-AUDIT-001 | Event 1102 |
| Pattern Map | PM-UC06-001 | Routes event 1102 to the Pattern Template below |
| Pattern Template | PT-UC06-001 | 1102: direct detection and correlation signal, on the high-priority path |
| Correlation Map | CM-UC06-001 | Routes the signal above, and the High and Critical detections from other scenarios, to the Correlation Templates below |
| Correlation Template | CT-UC06-001 | Threshold: repeated clearing on one device |
| Correlation Template | CT-UC06-002 | Threshold: clearing on several devices |
| Correlation Template | CT-UC06-003 | Sequence: serious detection then clearing |

| Scenario | Pattern Template | Correlation Template |
|---|---|---|
| DET-S-044 | PT-UC06-001 | N/A |
| DET-S-045 | PT-UC06-001 | CT-UC06-001 |
| DET-S-046 | PT-UC06-001 | CT-UC06-002 |
| DET-S-047 | PT-UC06-001, plus matches from other scenarios | CT-UC06-003 |

Maps contain routing only and Templates contain the rules, as DET-007 to DET-009 and COR-005 require.

**OCSF mapping (Gate 3 reference, normalization architecture §6.1):** 1102 → Event Log Activity (1008) activity `1 Clear` (`log_name="Security"`, `log_provider="Microsoft-Windows-Security-Auditing"`). For DET-S-047, `CM-UC06-001` also routes a severity-filtered cross-scenario signal (`severity_ids=[4,5]`) to `CT-UC06-003`; see mapping proposal §5.3.

---

## 5. MITRE ATT&CK mapping (proposed)

ATT&CK data version: **v20.1**. Mapping rules follow MIT-001 (state when a detection cannot be reliably mapped) and MIT-003 (record the data version).

| Scenario | Tactic | Technique | Confidence | Note |
|---|---|---|---|---|
| DET-S-044 | Defense Impairment | T1685.005 Disable or Modify Tools: Clear Windows Event Logs | High | Direct fit. |
| DET-S-045 | Defense Impairment | T1685.005 | High | Inherited. |
| DET-S-046 | Defense Impairment | T1685.005 | High | Inherited. |
| DET-S-047 | Defense Impairment | T1685.005 | High | The earlier detection keeps its own mapping. |

In ATT&CK v20, this technique carries the ID T1685.005. In earlier versions, it was T1070.001, and the site now redirects the old ID.

---

## 6. Ownership and lifecycle

| Field | Value |
|---|---|
| Content owner | Detection content owner |
| Lifecycle status | Approved for Phase 1 MVP (2026-11-28) |
| Sign-off | Approved 2026-11-28 (B-1) - Severity, MITRE mapping, template identifiers, window and threshold values |

---

## 7. Traceability

| Item | Reference |
|---|---|
| Use case | UC-06 |
| MDR requirements | MDR-003, MDR-005, MDR-007, MDR-008 |
| Detection requirements | DET-005 to DET-010 |
| Correlation requirements (multi-event scenarios) | COR-001 to COR-006 |
| MITRE requirements | MIT-001, MIT-003 |
| UC-06 components | AGT-004, AGT-008, BKD-005, NRM-003, DET-006, RSK-001, INC-001, INC-002, NTF-001 |

| UC-06 rule | Covered by |
|---|---|
| Event 1102 generates a detection | DET-S-044 |
| Configured P0 priority | DET-S-044, section 1.4 |
| Not delayed by noncritical processing | Section 1.4 |
| Device, account and timestamp included | All scenarios |
| Available for incident generation and notification | All scenarios |
| Repeated clearing kept and associated | DET-S-045 to DET-S-047 |
