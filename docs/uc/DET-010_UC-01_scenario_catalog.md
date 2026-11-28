# DET-010 Detection Scenario Catalog: UC-01 Malware Detection and Remediation

**Document purpose:** Defines the MVP detection scenarios for UC-01. It is the input for the contract phase (Event Template, Pattern Template and Correlation Template definitions).
**Status:** APPROVED - PHASE 1 MVP (2026-11-28). Detection content owner sign-off recorded (B-1); previously *proposed* values are approved for Phase 1 MVP.
**Release:** MVP | **Priority:** P0 | **Platform:** Windows 10 and 11 | **Source:** Microsoft Defender events only

---

## 1. Context

### 1.1 What UC-01 needs
Detect malware on monitored Windows endpoints and tell whether it was successfully remediated (UC-01 objective).

### 1.2 Single-event and multi-event scenarios
| Type | Meaning | Handled by |
|---|---|---|
| Single-event | One Defender event is enough to raise a detection. | Pattern Template (DET-009) |
| Multi-event | Several related events, together, raise a detection (sequence or threshold within a time window). | Correlation Template (COR-006), fed by Pattern Template signals |

A Pattern Template can emit a direct detection, a correlation signal, or both (DET-009). The single-event scenarios below emit both where a multi-event scenario depends on them.

### 1.3 Source events (reference only)
Event IDs are source references. Field names and schema mappings belong to Gate 3.

| Event ID | Meaning (Microsoft Defender) |
|---|---|
| 1116 | Malware detected |
| 1117 | Action taken to protect (remediation succeeded) |
| 1118 | Action failed (remediation error) |
| 1119 | Action critically failed (critical remediation error) |

Event meanings are from general Defender documentation and should be re-checked at Gate 3.

### 1.4 Rules that apply to every scenario
- Events from different tenants are never associated (COR-001).
- Correlation windows and ordering use the event occurrence time, not arrival time (COR-006).
- Duplicate or replayed events are counted once (COR-006).
- Every detection links back to its original Defender events (UC-01 acceptance criteria).
- If remediation status is not available, the detection is kept and remediation status is shown as "unknown".

---

## 2. Severity approach

Severity is decided from two questions:

- **Impact:** how bad is it for the endpoint and tenant if this activity is real?
- **Threat level:** how likely is it that the threat is still active right now?

| Impact \ Threat | Low | Medium | High |
|---|---|---|---|
| **High** | Medium | High | Critical |
| **Medium** | Low | Medium | High |
| **Low** | Low | Low | Medium |

Levels: **Critical, High, Medium, Low.** Critical is needed because UC-01 requires a critical alert when remediation fails.

---

## 3. Scenario catalog

### 3.1 Single-event scenarios

| ID | Ver | Scenario | Event IDs | Impact | Threat | Severity | Reasoning |
|---|---|---|---|---|---|---|---|
| DET-S-001 | 1.0 | Malware detected | 1116 | Medium | Medium | **Medium** | Malware was found on the endpoint, but the outcome is not yet known. |
| DET-S-002 | 1.0 | Malware remediated successfully | 1117 | Low | Low | **Low** | Defender removed or blocked the threat. Kept for visibility and audit. |
| DET-S-003 | 1.0 | Malware remediation failed | 1118 | High | High | **Critical** | Malware was found and could not be handled. It is likely still on the endpoint. |
| DET-S-004 | 1.0 | Malware remediation critically failed | 1119 | High | High | **Critical** | Same as above, with a critical error during the action. |

### 3.2 Multi-event scenarios

| ID | Ver | Scenario | Events involved | Condition (proposed) | Impact | Threat | Severity | Reasoning |
|---|---|---|---|---|---|---|---|---|
| DET-S-005 | 1.0 | Malware detected, then remediation failed | 1116 then 1118 or 1119 | Same tenant, device and threat, within 1 hour | High | High | **Critical** | Confirms the detected malware was not removed. Gives the analyst the full story in one incident. |
| DET-S-006 | 1.0 | Malware detected, then remediated | 1116 then 1117 | Same tenant, device and threat, within 1 hour | Low | Low | **Low** | Closes the activity as handled. Updates the remediation status of the original detection. |
| DET-S-007 | 1.0 | Repeated malware detection on one device | 1116 (repeated) | 3 or more detections, same device, within 24 hours | Medium | High | **High** | Repeated detections suggest reinfection or an unresolved source. |
| DET-S-008 | 1.0 | Same malware on multiple devices | 1116 (repeated) | Same threat on 2 or more devices of one tenant within 24 hours | High | Medium | **High** | May indicate spread. Cross-device correlation is allowed only when the template permits it (COR-001). |

The window and threshold numbers are *proposed* defaults. They are configurable, and the owner confirms them.

---

## 4. Template references (proposed identifiers)

| Scenario | Event Template | Pattern Map | Pattern Template | Pattern output | Correlation Map | Correlation Template |
|---|---|---|---|---|---|---|
| DET-S-001 | ET-DEF-001 | PM-UC01-001 | PT-UC01-001 | Direct detection and correlation signal | CM-UC01-001 | Feeds CT-UC01-001, 002, 003, 004 |
| DET-S-002 | ET-DEF-001 | PM-UC01-001 | PT-UC01-002 | Direct detection and correlation signal | CM-UC01-001 | Feeds CT-UC01-002 |
| DET-S-003 | ET-DEF-001 | PM-UC01-001 | PT-UC01-003 | Direct detection and correlation signal | CM-UC01-001 | Feeds CT-UC01-001 |
| DET-S-004 | ET-DEF-001 | PM-UC01-001 | PT-UC01-004 | Direct detection and correlation signal | CM-UC01-001 | Feeds CT-UC01-001 |
| DET-S-005 | ET-DEF-001 | PM-UC01-001 | PT-UC01-001, 003, 004 | Correlation signal | CM-UC01-001 | CT-UC01-001 (sequence) |
| DET-S-006 | ET-DEF-001 | PM-UC01-001 | PT-UC01-001, 002 | Correlation signal | CM-UC01-001 | CT-UC01-002 (sequence) |
| DET-S-007 | ET-DEF-001 | PM-UC01-001 | PT-UC01-001 | Correlation signal | CM-UC01-001 | CT-UC01-003 (threshold) |
| DET-S-008 | ET-DEF-001 | PM-UC01-001 | PT-UC01-001 | Correlation signal | CM-UC01-001 | CT-UC01-004 (cross-device threshold) |

ET-DEF-001 supports Defender events 1116 to 1119. Maps contain routing only and Templates contain the rules, as DET-007 to DET-009 and COR-005 require.

**OCSF mapping (Gate 3 reference, normalization architecture §6.1):** Defender malware alerts 1116-1119 are **explicitly-unmapped** (no faithful OCSF 1.3.0 class) and are never normalized into Detection Finding (2004); ET-DEF-001 declares the required source attributes (`event_id`, `threat_name`, `severity`, `action`, `action_success`, `remediation_status`). DET-S-005/006/008 group on `threat_key` derived from `threat_name`/`threat_id` (mapping proposal §3, §5.2). DET-S-006 emits a new finding that references the original via `related_finding_ids` (mapping proposal §5.4).

---

## 5. MITRE ATT&CK mapping (proposed)

ATT&CK data version: **v20.1**. Mapping rules follow MIT-001 (state when a detection cannot be reliably mapped) and MIT-003 (record the data version).

| Scenario | Tactic | Technique | Confidence | Note |
|---|---|---|---|---|
| DET-S-001 | Execution (TA0002) | T1204.002 User Execution: Malicious File | Low to medium | Best-fit candidate. Defender confirms a malicious file, not how it arrived or ran. |
| DET-S-002 | None | Cannot be reliably mapped | n/a | Reports the response outcome, not attacker behavior. |
| DET-S-003 | None | Cannot be reliably mapped | n/a | Same as above. |
| DET-S-004 | None | Cannot be reliably mapped | n/a | Same as above. |
| DET-S-005 | Execution (TA0002) | T1204.002 (inherited from DET-S-001) | Low to medium | The failed outcome adds severity, not a new technique. |
| DET-S-006 | None | Cannot be reliably mapped | n/a | Outcome only. |
| DET-S-007 | Execution (TA0002) | T1204.002 (inherited) | Low | Repetition adds severity, not a new technique. |
| DET-S-008 | None | Cannot be reliably mapped | n/a | Same malware on several devices does not prove a specific technique. Spread is not claimed. |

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
| Use case | UC-01 |
| MDR requirements | MDR-003, MDR-005, MDR-007 |
| Detection requirements | DET-005, DET-006, DET-007, DET-008, DET-009, DET-010 |
| Correlation requirements (multi-event scenarios) | COR-001, COR-002, COR-003, COR-004, COR-005, COR-006 |
| MITRE requirements | MIT-001, MIT-003 |
| UC-01 components | AGT-004, AGT-008, BKD-005, NRM-003, DET-006, RSK-001, INC-001, INC-002, NTF-001 |

| UC-01 rule | Covered by |
|---|---|
| Detection when malware is identified | DET-S-001 |
| Successful and failed outcomes are distinguishable | DET-S-002, DET-S-003, DET-S-004 |
| Failed remediation gets higher severity | DET-S-003, DET-S-004, DET-S-005 (Critical) |
| Remediation status unknown is kept | DET-S-001 (status "unknown" until DET-S-005 or DET-S-006 updates it) |
| Related events belong to the same activity | DET-S-005, DET-S-006 |
| Traceable to original events | All scenarios |
