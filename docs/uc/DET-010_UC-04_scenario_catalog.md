# DET-010 Detection Scenario Catalog: UC-04 Persistence Mechanism Detection

**Document purpose:** Defines the MVP detection scenarios for UC-04. It is the input for the contract phase (Event Template, Pattern Template and Correlation Template definitions).
**Status:** APPROVED - PHASE 1 MVP (2026-11-28). Detection content owner sign-off recorded (B-1); previously *proposed* values are approved for Phase 1 MVP.
**Release:** MVP | **Priority:** P0 | **Platform:** Windows 10 and 11 | **Source:** Windows Security and System events

---

## 1. Context

### 1.1 What UC-04 needs
Identify potentially suspicious persistence mechanisms created through Windows services and scheduled tasks (UC-04 objective).

### 1.2 Single-event and multi-event scenarios
| Type | Meaning | Handled by |
|---|---|---|
| Single-event | One event is enough to raise a detection. | Pattern Template (DET-009) |
| Multi-event | Several related events, together, raise a detection (sequence or threshold within a time window). | Correlation Template (COR-006), fed by Pattern Template signals |

### 1.3 Source events (reference only)
Event IDs are source references. Field names and schema mappings belong to Gate 3.

| Event ID | Meaning |
|---|---|
| 4697 | Service installed (Security log) |
| 7045 | Service installed (System log) |
| 4698 | Scheduled task created |
| 4700 | Scheduled task enabled |
| 4701 | Scheduled task disabled |
| 4702 | Scheduled task updated |
| 4688 | Process creation |

### 1.4 Rules that apply to every scenario
- Not every service or task change is malicious. A direct detection is raised only when the event matches the configured suspicious conditions.
- Each detection includes the service or task name, executable path, initiating account and affected device where available.
- If executable details are missing, the detection is still raised with the available evidence and the missing details are identified.
- Process creation events that arrive separately or later are associated when enough information exists (same device and same executable).
- Events from different tenants are never associated (COR-001).
- Correlation windows use event occurrence time (COR-006). Duplicate events are counted once.
- Every detection links back to the original events.

---

## 2. Severity approach

Severity is decided from two questions:

- **Impact:** how bad is it for the endpoint and tenant if this activity is real?
- **Threat level:** how likely is it that the activity is malicious?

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
| DET-S-028 | 1.0 | Suspicious service installed | 4697, 7045 | Matches the configured suspicious service conditions | High | Medium | **High** | A service can run automatically with high privileges. The conditions reduce false alarms, but installers can still match. |
| DET-S-029 | 1.0 | Suspicious scheduled task created | 4698 | Matches the configured suspicious task conditions | Medium | Medium | **Medium** | A task keeps code running. Less powerful than a service, and common in admin work. |
| DET-S-030 | 1.0 | Suspicious scheduled task changed | 4700, 4701, 4702 | Matches the configured suspicious task conditions | Medium | Medium | **Medium** | An existing task can be changed to run something new. |

### 3.2 Multi-event scenarios

| ID | Ver | Scenario | Events involved | Condition (proposed) | Impact | Threat | Severity | Reasoning |
|---|---|---|---|---|---|---|---|---|
| DET-S-031 | 1.0 | Service installed, then its program runs | 4697 or 7045, then 4688 | Same device and executable, within 10 minutes | High | High | **High** | Shows the new service actually started its program. Impact is High, but installers behave the same, so threat stays at High, not Critical. |
| DET-S-032 | 1.0 | Scheduled task created, then its program runs | 4698 then 4688 | Same device and executable, within 1 hour | Medium | High | **High** | Confirms the task launched its program soon after creation. |
| DET-S-033 | 1.0 | Service and scheduled task on the same device | 4697 or 7045, and 4698, in any order | Same device and initiating account, within 30 minutes | High | High | **Critical** | Two persistence methods set up together suggest deliberate persistence. |
| DET-S-034 | 1.0 | Burst of persistence changes | 4697, 7045, 4698, 4702 (repeated) | 3 or more events on one device within 1 hour | High | Medium | **High** | Many changes in a short time can mean an installer or an attacker. |

The window and threshold numbers are *proposed* defaults. They are configurable, and the owner confirms them.

### 3.3 Supporting events
Process creation (4688) does not raise a detection on its own. It is sent as a correlation signal for every process creation. The Correlation Template keeps only the signals that match an open correlation activity (same device and same executable as a new service or task).

---

## 4. Template references (proposed identifiers)

| Template | Identifier | Covers |
|---|---|---|
| Event Template | ET-WIN-SVC-001 | Windows Service Activity (201004): events 4697, 7045 |
| Event Template | ET-WIN-TASK-001 | Scheduled Job Activity (1006): events 4698, 4700, 4701, 4702 |
| Event Template | ET-WIN-PROC-001 | Process Activity (1007): event 4688 |
| Pattern Map | PM-UC04-001 | Routes the events above to the Pattern Templates below |
| Pattern Template | PT-UC04-001 | 4697, 7045: correlation signal, plus direct detection when conditions match |
| Pattern Template | PT-UC04-002 | 4698: correlation signal, plus direct detection when conditions match |
| Pattern Template | PT-UC04-003 | 4700, 4701, 4702: correlation signal, plus direct detection when conditions match |
| Pattern Template | PT-UC04-004 | 4688: correlation signal only |
| Correlation Map | CM-UC04-001 | Routes the signals above to the Correlation Templates below |
| Correlation Template | CT-UC04-001 | Sequence: service installed then process runs |
| Correlation Template | CT-UC04-002 | Sequence: task created then process runs |
| Correlation Template | CT-UC04-003 | Unordered: service and task on one device |
| Correlation Template | CT-UC04-004 | Threshold: burst of persistence changes |

| Scenario | Pattern Template | Correlation Template |
|---|---|---|
| DET-S-028 | PT-UC04-001 | N/A |
| DET-S-029 | PT-UC04-002 | N/A |
| DET-S-030 | PT-UC04-003 | N/A |
| DET-S-031 | PT-UC04-001, 004 | CT-UC04-001 |
| DET-S-032 | PT-UC04-002, 004 | CT-UC04-002 |
| DET-S-033 | PT-UC04-001, 002 | CT-UC04-003 |
| DET-S-034 | PT-UC04-001, 002, 003 | CT-UC04-004 |

Maps contain routing only and Templates contain the rules, as DET-007 to DET-009 and COR-005 require.

**OCSF mapping (Gate 3 reference, normalization architecture §6.1):** 4697/7045 → Windows Service Activity (201004, `win` extension) activity `1 Create`; 4698→Create (1), 4700→Enable (4), 4701→Disable (5), 4702→Update (2) on Scheduled Job Activity (1006); 4688 → Process Activity (1007) activity `1 Launch`. `PM-UC04-001` routes all three Event Templates. `PT-UC04-001` references `suspicious_service_conditions`; `PT-UC04-002/003` reference `suspicious_task_conditions` (mapping proposal §4.5-4.6).

---

## 5. MITRE ATT&CK mapping (proposed)

ATT&CK data version: **v20.1**. Mapping rules follow MIT-001 (state when a detection cannot be reliably mapped) and MIT-003 (record the data version).

| Scenario | Tactic | Technique | Confidence | Note |
|---|---|---|---|---|
| DET-S-028 | Persistence, Privilege Escalation | T1543.003 Create or Modify System Process: Windows Service | Medium | Direct fit for service installation. |
| DET-S-029 | Execution, Persistence, Privilege Escalation | T1053.005 Scheduled Task/Job: Scheduled Task | Medium | Direct fit for task creation. |
| DET-S-030 | Execution, Persistence, Privilege Escalation | T1053.005 Scheduled Task/Job: Scheduled Task | Low to medium | Task changes are covered by the same technique. |
| DET-S-031 | Persistence, Privilege Escalation | T1543.003 | Medium to high | The program running confirms the service works. |
| DET-S-032 | Execution, Persistence, Privilege Escalation | T1053.005 | Medium to high | The program running confirms the task works. |
| DET-S-033 | Persistence, Privilege Escalation; Execution | T1543.003; T1053.005 | Medium | Both techniques are present. |
| DET-S-034 | Persistence, Privilege Escalation; Execution | T1543.003; T1053.005 | Low | Volume alone is weak evidence. |

---

## 6. Ownership and lifecycle

| Field | Value |
|---|---|
| Content owner | Detection content owner |
| Lifecycle status | Approved for Phase 1 MVP (2026-11-28) |
| Sign-off | Approved 2026-11-28 (B-1) - Severity, MITRE mapping, template identifiers, window and threshold values, suspicious service and task conditions |

---

## 7. Traceability

| Item | Reference |
|---|---|
| Use case | UC-04 |
| MDR requirements | MDR-003, MDR-004, MDR-005, MDR-007 |
| Detection requirements | DET-005 to DET-010 |
| Correlation requirements | COR-001 to COR-006 |
| MITRE requirements | MIT-001, MIT-003 |
| UC-04 components | AGT-004, BKD-005, NRM-003, DET-006, COR-001, COR-002, RSK-001, INC-001, INC-002 |

| UC-04 rule | Covered by |
|---|---|
| New services and tasks identifiable | DET-S-028, DET-S-029 |
| Task changes and enablement identifiable | DET-S-030 |
| Launched executable or process included | DET-S-031, DET-S-032 |
| Suspicious activity separated from ordinary changes | Section 1.4 (configured suspicious conditions) |
| Device and account information included | All scenarios |
