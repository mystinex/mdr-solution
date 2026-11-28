# DET-010 Detection Scenario Catalog: UC-02 Suspicious Login and Privilege Activity

**Document purpose:** Defines the MVP detection scenarios for UC-02. It is the input for the contract phase (Event Template, Pattern Template and Correlation Template definitions).
**Status:** APPROVED - PHASE 1 MVP (2026-11-28). Detection content owner sign-off recorded (B-1); previously *proposed* values are approved for Phase 1 MVP.
**Release:** MVP | **Priority:** P0 | **Platform:** Windows 10 and 11 | **Source:** Windows Security audit events

---

## 1. Context

### 1.1 What UC-02 needs
Identify suspicious authentication activity by correlating failed logins, successful logins and privileged access (UC-02 objective).

### 1.2 Single-event and multi-event scenarios
| Type | Meaning | Handled by |
|---|---|---|
| Single-event | One event is enough to raise a detection. | Pattern Template (DET-009) |
| Multi-event | Several related events, together, raise a detection (sequence or threshold within a time window). | Correlation Template (COR-006), fed by Pattern Template signals |

### 1.3 Source events (reference only)
Event IDs are source references. Field names and schema mappings belong to Gate 3.

| Event ID | Meaning |
|---|---|
| 4625 | Failed logon |
| 4624 | Successful logon |
| 4648 | Logon using explicit credentials |
| 4672 | Special privileges assigned to a new logon |
| 4740 | User account locked out |

### 1.4 Rules that apply to every scenario
- Events are associated using account, source, device and event occurrence time where available.
- Events from different accounts, devices or tenants are never associated (COR-001).
- Late or out-of-order events are correlated by occurrence time within the configured window, not by arrival time (COR-006).
- If some events are missing, the available evidence is kept and the detection never claims the full sequence was observed.
- Duplicate or replayed events are counted once (COR-006).
- Every detection includes the account, source, affected device, timestamps and supporting events, and links back to the original events.

---

## 2. Severity approach

Severity is decided from two questions:

- **Impact:** how bad is it for the endpoint and tenant if this activity is real?
- **Threat level:** how likely is it that the threat is active right now?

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
| DET-S-009 | 1.0 | Account locked out | 4740 | Any lockout | Medium | Medium | **Medium** | A lockout can come from guessing attacks or from a user mistake. The user is blocked either way. |
| DET-S-010 | 1.0 | Privileged logon by an unexpected account | 4672 | Account is not on the configured list of expected privileged accounts | High | Low | **Medium** | Privileges were assigned, but 4672 is common for admins, so the threat is low until the account is shown to be unexpected. |

### 3.2 Multi-event scenarios

| ID | Ver | Scenario | Events involved | Condition (proposed) | Impact | Threat | Severity | Reasoning |
|---|---|---|---|---|---|---|---|---|
| DET-S-011 | 1.0 | Repeated failed logons on one account | 4625 (repeated) | 5 or more failures, same account and source, within 10 minutes | Medium | Medium | **Medium** | Looks like password guessing. No account was accessed yet. |
| DET-S-012 | 1.0 | Password spraying from one source | 4625 (repeated) | Failures on 5 or more different accounts from one source within 30 minutes | Medium | High | **High** | One source trying many accounts is a strong sign of an attack. |
| DET-S-013 | 1.0 | Failed logons leading to account lockout | 4625 then 4740 | 5 or more failures then a lockout, same account, within 30 minutes | Medium | High | **High** | Confirms the failures were real attempts and that the account was blocked. |
| DET-S-014 | 1.0 | Successful logon after failed logons | 4625 (repeated) then 4624 | 5 or more failures then a success, same account and source, within 30 minutes | High | Medium | **High** | The attacker may have guessed the password. A legitimate user who finally remembered it is also possible. |
| DET-S-015 | 1.0 | Successful logon and privileges after failed logons | 4625 (repeated), 4624, then 4672 | Failures, then success, then privileges assigned, same account, within 30 minutes | High | High | **Critical** | A likely guessed password that now has elevated rights. |
| DET-S-016 | 1.0 | Explicit-credential logon followed by privileges | 4648 then 4672 | Same account, within 5 minutes | High | Medium | **High** | Credentials may have been used to reach privileged access. This is also normal for some admin tools. |

The window and threshold numbers are *proposed* defaults. They are configurable, and the owner confirms them.

### 3.3 Supporting events
Events 4625, 4624 and 4648 do not raise a detection on their own. Doing so would alert on every single failed logon. They feed the multi-event scenarios as correlation signals.

---

## 4. Template references (proposed identifiers)

| Template | Identifier | Covers |
|---|---|---|
| Event Template | ET-SEC-LOGON-001 | Authentication (3002): events 4624, 4625, 4648 |
| Event Template | ET-SEC-PRIV-001 | Authorize Session (3003): event 4672 |
| Event Template | ET-SEC-LOCK-001 | Account Change (3001): event 4740 |
| Pattern Map | PM-UC02-001 | Routes the events above to the Pattern Templates below |
| Pattern Template | PT-UC02-001 | 4625: correlation signal only |
| Pattern Template | PT-UC02-002 | 4624: correlation signal only |
| Pattern Template | PT-UC02-003 | 4648: correlation signal only |
| Pattern Template | PT-UC02-004 | 4672: correlation signal, plus direct detection when the account is not expected |
| Pattern Template | PT-UC02-005 | 4740: direct detection and correlation signal |
| Correlation Map | CM-UC02-001 | Routes the signals above to the Correlation Templates below |
| Correlation Template | CT-UC02-001 | Threshold: repeated failures, same account |
| Correlation Template | CT-UC02-002 | Threshold: failures across many accounts, same source |
| Correlation Template | CT-UC02-003 | Sequence: failures then lockout |
| Correlation Template | CT-UC02-004 | Sequence: failures then success |
| Correlation Template | CT-UC02-005 | Sequence: failures, success, then privileges |
| Correlation Template | CT-UC02-006 | Sequence: explicit credentials then privileges |

| Scenario | Pattern Template | Correlation Template |
|---|---|---|
| DET-S-009 | PT-UC02-005 | N/A |
| DET-S-010 | PT-UC02-004 | N/A |
| DET-S-011 | PT-UC02-001 | CT-UC02-001 |
| DET-S-012 | PT-UC02-001 | CT-UC02-002 |
| DET-S-013 | PT-UC02-001, 005 | CT-UC02-003 |
| DET-S-014 | PT-UC02-001, 002 | CT-UC02-004 |
| DET-S-015 | PT-UC02-001, 002, 004 | CT-UC02-005 |
| DET-S-016 | PT-UC02-003, 004 | CT-UC02-006 |

Maps contain routing only and Templates contain the rules, as DET-007 to DET-009 and COR-005 require.

**OCSF mapping (Gate 3 reference, normalization architecture §6.1):** 4624/4625/4648 → Authentication (3002) activity `1 Logon` (`status_id` Success/Failure); 4672 → Authorize Session (3003) activity `1 Assign Privileges`; 4740 → Account Change (3001) activity `9 Lock`. `PM-UC02-001` routes all three Event Templates. `PT-UC02-004` references the `expected_privileged_accounts` config (mapping proposal §4.4).

---

## 5. MITRE ATT&CK mapping (proposed)

ATT&CK data version: **v20.1**. Mapping rules follow MIT-001 (state when a detection cannot be reliably mapped) and MIT-003 (record the data version).

| Scenario | Tactic | Technique | Confidence | Note |
|---|---|---|---|---|
| DET-S-009 | None | Cannot be reliably mapped | n/a | A lockout alone does not show an attack. |
| DET-S-010 | None | Cannot be reliably mapped | n/a | Privileged logons are normal activity. |
| DET-S-011 | Credential Access | T1110 Brute Force | Medium | Cannot tell guessing from other methods with these events. |
| DET-S-012 | Credential Access | T1110.003 Password Spraying | Medium | Many accounts from one source. |
| DET-S-013 | Credential Access | T1110 Brute Force | Medium | The lockout supports the guessing pattern. |
| DET-S-014 | Credential Access; Stealth, Persistence, Privilege Escalation, Initial Access | T1110 Brute Force; T1078 Valid Accounts | Medium | T1078 applies once a login succeeds. |
| DET-S-015 | Credential Access; Stealth, Persistence, Privilege Escalation, Initial Access | T1110 Brute Force; T1078 Valid Accounts | Medium | Privileges assigned add severity, not a new technique. |
| DET-S-016 | Stealth, Persistence, Privilege Escalation, Initial Access | T1078 Valid Accounts | Low | Explicit credentials can be normal. |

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
| Use case | UC-02 |
| MDR requirements | MDR-003, MDR-004, MDR-005, MDR-007 |
| Detection requirements | DET-002, DET-003, DET-005 to DET-010 |
| Correlation requirements | COR-001 to COR-006 |
| MITRE requirements | MIT-001, MIT-003 |
| UC-02 components | AGT-004, BKD-005, NRM-003, NRM-006, DET-002, DET-003, COR-001, COR-002, COR-003, COR-004, RSK-001, INC-001, INC-002 |

| UC-02 rule | Covered by |
|---|---|
| Failed and successful logins can be identified | DET-S-011 to DET-S-015 |
| Success after suspicious failures | DET-S-014, DET-S-015 |
| Associated privileged access | DET-S-010, DET-S-015, DET-S-016 |
| Late and out-of-order events handled | Section 1.4 (occurrence time within the window) |
| Different tenants never correlated | Section 1.4 |
| Detection includes supporting events and account/source | All scenarios |
