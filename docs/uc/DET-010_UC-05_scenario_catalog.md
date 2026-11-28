# DET-010 Detection Scenario Catalog: UC-05 Windows Defender Protection Change

**Document purpose:** Defines the MVP detection scenarios for UC-05. It is the input for the contract phase (Event Template, Pattern Template and Correlation Template definitions).
**Status:** APPROVED - PHASE 1 MVP (2026-11-28). Detection content owner sign-off recorded (B-1); previously *proposed* values are approved for Phase 1 MVP.
**Release:** MVP | **Priority:** P0 | **Platform:** Windows 10 and 11 | **Source:** Microsoft Defender events

---

## 1. Context

### 1.1 What UC-05 needs
Identify changes to Microsoft Defender protection that may weaken endpoint security (UC-05 objective).

### 1.2 Single-event and multi-event scenarios
| Type | Meaning | Handled by |
|---|---|---|
| Single-event | One event is enough to raise a detection. | Pattern Template (DET-009) |
| Multi-event | Several related events, together, raise a detection (sequence or threshold within a time window). | Correlation Template (COR-006), fed by Pattern Template signals |

### 1.3 Source events (reference only)
Event IDs are source references. Field names and schema mappings belong to Gate 3.

| Event ID | Meaning |
|---|---|
| 5000 | Antimalware protection enabled |
| 5001 | Antimalware protection disabled |
| 5004 | Antimalware protection configuration changed |
| 5007 | Configuration changed |
| 5010 to 5012 | Defender protection-related events |
| 5013 | Tamper Protection blocked a change |

The exact meaning of each event from 5010 to 5012 is confirmed at Gate 3.

### 1.4 Rules that apply to every scenario
- Event 5013 means a change was blocked. It is never reported as confirmation that protection was disabled.
- A configuration change with an unknown security impact is identified as a change. It is not automatically classed as protection being disabled.
- If protection is re-enabled after being disabled, the original disabling detection is kept and the recovery event is associated with it.
- Each detection includes the affected device, the change details and the supporting events.
- Whether a change weakens protection is decided from configured criteria.
- Events from different tenants are never associated (COR-001).
- Correlation windows use event occurrence time (COR-006). Duplicate events are counted once.
- Every detection links back to the original events.

---

## 2. Severity approach

Severity is decided from two questions:

- **Impact:** how bad is it for the endpoint and tenant if this change is real and takes effect?
- **Threat level:** how likely is it that the change is hostile?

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
| DET-S-035 | 1.0 | Defender protection disabled | 5001 | Any occurrence | High | High | **Critical** | The endpoint is left without antimalware protection, and attackers often do this on purpose. |
| DET-S-036 | 1.0 | Defender protection disabled or weakened | 5010 to 5012 | Event shows protection disabled or weakened, per configured criteria | High | Medium | **High** | Protection is reduced. The exact event meanings are confirmed at Gate 3. |
| DET-S-037 | 1.0 | Defender configuration change that weakens protection | 5004, 5007 | Change matches the configured weakening criteria | High | Medium | **High** | A setting was changed in a way that lowers protection. |
| DET-S-038 | 1.0 | Defender configuration change, impact unknown | 5004, 5007 | Change does not match the weakening criteria | Low | Low | **Low** | Recorded for visibility. Not assumed to weaken protection. |
| DET-S-039 | 1.0 | Tamper Protection blocked a change | 5013 | Any occurrence | Low | High | **Medium** | Protection held, so impact is low. Something tried to change it, so the threat is high. |

### 3.2 Multi-event scenarios

| ID | Ver | Scenario | Events involved | Condition (proposed) | Impact | Threat | Severity | Reasoning |
|---|---|---|---|---|---|---|---|---|
| DET-S-040 | 1.0 | Protection disabled, then re-enabled | 5001 then 5000 | Same device, within 24 hours | Medium | Medium | **Medium** | The device had an unprotected window. The original disabling detection stays as raised. |
| DET-S-041 | 1.0 | Repeated Tamper Protection blocks | 5013 (repeated) | 3 or more on one device within 1 hour | Medium | High | **High** | Repeated attempts suggest something is actively trying to disable protection. |
| DET-S-042 | 1.0 | Protection disabled on several devices | 5001 (repeated) | 3 or more devices of one tenant within 1 hour | High | High | **Critical** | Wide-scale disabling is likely an attack, or a serious configuration mistake. |
| DET-S-043 | 1.0 | Tamper Protection blocked, then protection disabled | 5013 then 5001 | Same device, within 30 minutes | High | High | **Critical** | Protection was disabled after a block, so the attempt may have found another way. |

The window and threshold numbers are *proposed* defaults. They are configurable, and the owner confirms them.

### 3.3 Supporting events
Event 5000 (protection enabled) does not raise a detection on its own. It is a correlation signal used by DET-S-040.

---

## 4. Template references (proposed identifiers)

| Template | Identifier | Covers |
|---|---|---|
| Event Template | ET-DEF-002 | Events 5000, 5001, 5004, 5007, 5010 to 5013 |
| Pattern Map | PM-UC05-001 | Routes the events above to the Pattern Templates below |
| Pattern Template | PT-UC05-001 | 5001: direct detection and correlation signal |
| Pattern Template | PT-UC05-002 | 5010 to 5012: direct detection and correlation signal |
| Pattern Template | PT-UC05-003 | 5004, 5007 matching weakening criteria: direct detection |
| Pattern Template | PT-UC05-004 | 5004, 5007 not matching weakening criteria: direct detection |
| Pattern Template | PT-UC05-005 | 5013: direct detection and correlation signal |
| Pattern Template | PT-UC05-006 | 5000: correlation signal only |
| Correlation Map | CM-UC05-001 | Routes the signals above to the Correlation Templates below |
| Correlation Template | CT-UC05-001 | Sequence: disabled then re-enabled |
| Correlation Template | CT-UC05-002 | Threshold: repeated Tamper Protection blocks |
| Correlation Template | CT-UC05-003 | Threshold: disabled across several devices |
| Correlation Template | CT-UC05-004 | Sequence: Tamper Protection block then disabled |

| Scenario | Pattern Template | Correlation Template |
|---|---|---|
| DET-S-035 | PT-UC05-001 | N/A |
| DET-S-036 | PT-UC05-002 | N/A |
| DET-S-037 | PT-UC05-003 | N/A |
| DET-S-038 | PT-UC05-004 | N/A |
| DET-S-039 | PT-UC05-005 | N/A |
| DET-S-040 | PT-UC05-001, 006 | CT-UC05-001 |
| DET-S-041 | PT-UC05-005 | CT-UC05-002 |
| DET-S-042 | PT-UC05-001 | CT-UC05-003 |
| DET-S-043 | PT-UC05-001, 005 | CT-UC05-004 |

Maps contain routing only and Templates contain the rules, as DET-007 to DET-009 and COR-005 require.

**OCSF mapping (Gate 3 reference, normalization architecture §6.1):** events 5000-5013 map to Device Config State Change (5019) activity `1 Log`; 5000 → state `Enabled (2)`, 5001 → state `Disabled (1)`, 5004/5007 → state `Other (99)`. Event 5013 is a blocked attempt (`action_id=2 Denied`, `disposition_id=2 Blocked`) and is never recorded as `state Disabled`. `PT-UC05-003/004` reference `defender_weakening_criteria` (mapping proposal §4.7). The meaning of 5010-5012 was not confirmed; **B-4 fallback accepted (2026-11-28)** — `PT-UC05-002`/DET-S-036 is scoped out of MVP activation, events remain mapped to `5019` `state Other (99)` and raw fields preserved in `unmapped.defender.*`.

---

## 5. MITRE ATT&CK mapping (proposed)

ATT&CK data version: **v20.1**. Mapping rules follow MIT-001 (state when a detection cannot be reliably mapped) and MIT-003 (record the data version).

| Scenario | Tactic | Technique | Confidence | Note |
|---|---|---|---|---|
| DET-S-035 | Defense Impairment | T1685 Disable or Modify Tools | Medium to high | Direct fit for turning off a security tool. |
| DET-S-036 | Defense Impairment | T1685 Disable or Modify Tools | Medium | Fits when protection is reduced. |
| DET-S-037 | Defense Impairment | T1685 Disable or Modify Tools | Medium | Fits when the setting weakens protection. |
| DET-S-038 | None | Cannot be reliably mapped | n/a | Impact is unknown. |
| DET-S-039 | Defense Impairment | T1685 Disable or Modify Tools | Low | The change was blocked, so only an attempt is shown. |
| DET-S-040 | Defense Impairment | T1685 Disable or Modify Tools | Medium | Inherited from the disabling event. |
| DET-S-041 | Defense Impairment | T1685 Disable or Modify Tools | Low to medium | Repeated attempts. |
| DET-S-042 | Defense Impairment | T1685 Disable or Modify Tools | Medium | Seen on several devices. |
| DET-S-043 | Defense Impairment | T1685 Disable or Modify Tools | Medium to high | A blocked attempt followed by success. |

In ATT&CK v20, this technique carries the ID T1685. In earlier versions, it was T1562.001, and the site now redirects the old ID.

---

## 6. Ownership and lifecycle

| Field | Value |
|---|---|
| Content owner | Detection content owner |
| Lifecycle status | Approved for Phase 1 MVP (2026-11-28) |
| Sign-off | Approved 2026-11-28 (B-1) - Severity, MITRE mapping, template identifiers, window and threshold values, weakening criteria |

---

## 7. Traceability

| Item | Reference |
|---|---|
| Use case | UC-05 |
| MDR requirements | MDR-003, MDR-004, MDR-005, MDR-007 |
| Detection requirements | DET-005 to DET-010 |
| Correlation requirements | COR-001 to COR-006 |
| MITRE requirements | MIT-001, MIT-003 |
| UC-05 components | AGT-004, BKD-005, NRM-003, DET-006, COR-001, RSK-001, INC-001, INC-002 |

| UC-05 rule | Covered by |
|---|---|
| Enablement and disablement are distinguishable | DET-S-035, DET-S-040 |
| Configuration changes identifiable | DET-S-037, DET-S-038 |
| Tamper Protection blocks not reported as successful changes | DET-S-039, section 1.4 |
| Re-enabling associated with the original disabling | DET-S-040 |
| Weakening changes get appropriate severity | DET-S-035 to DET-S-037 |
| Device and evidence included | All scenarios |
