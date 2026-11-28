# DET-010 Detection Scenario Catalog: UC-03 Account and Security Group Change

**Document purpose:** Defines the MVP detection scenarios for UC-03. It is the input for the contract phase (Event Template, Pattern Template and Correlation Template definitions).
**Status:** APPROVED - PHASE 1 MVP (2026-11-28). Detection content owner sign-off recorded (B-1); previously *proposed* values are approved for Phase 1 MVP.
**Release:** MVP | **Priority:** P0 | **Platform:** Windows 10 and 11 | **Source:** Windows Security audit events

---

## 1. Context

### 1.1 What UC-03 needs
Identify potentially unauthorized account creation, account changes and changes to sensitive security groups (UC-03 objective).

### 1.2 Single-event and multi-event scenarios
| Type | Meaning | Handled by |
|---|---|---|
| Single-event | One event is enough to raise a detection. | Pattern Template (DET-009) |
| Multi-event | Several related events, together, raise a detection (sequence or threshold within a time window). | Correlation Template (COR-006), fed by Pattern Template signals |

### 1.3 Source events (reference only)
Event IDs are source references. Field names and schema mappings belong to Gate 3.

| Event ID | Meaning |
|---|---|
| 4720 | User account created |
| 4722 | Account enabled |
| 4723 | Password changed |
| 4724 | Password reset |
| 4725 | Account disabled |
| 4726 | Account deleted |
| 4728, 4729 | Member added to or removed from a global security group |
| 4732, 4733 | Member added to or removed from a local security group |
| 4738 | User account changed |
| 4741, 4742 | Computer account created or changed |
| 4756 | Member added to a universal security group |
| 4767 | User account unlocked |

### 1.4 Rules that apply to every scenario
- "Sensitive accounts" and "sensitive groups" come from configuration. This catalog does not list them.
- When a change involves a configured sensitive group, the configured severity and detection criteria apply.
- Each detection includes the affected account, the initiating account, the group and the available change details.
- If account or group information is incomplete, the available evidence is kept and the missing information is identified.
- Several events describing the same account modification (same affected account and initiating account, close in time) are grouped into one activity.
- Events from different tenants are never associated (COR-001).
- Correlation windows use event occurrence time (COR-006). Duplicate events are counted once.
- Every detection links back to the original events.

---

## 2. Severity approach

Severity is decided from two questions:

- **Impact:** how bad is it for the endpoint and tenant if this activity is real?
- **Threat level:** how likely is it that the activity is unauthorized?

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
| DET-S-017 | 1.0 | User account created | 4720 | Any creation | Medium | Medium | **Medium** | A new account can be a backdoor, but account creation is also routine admin work. |
| DET-S-018 | 1.0 | User account deleted | 4726 | Any deletion | Medium | Medium | **Medium** | Removes access and evidence of the account. Could also be normal cleanup. |
| DET-S-019 | 1.0 | Password change or reset on a sensitive account | 4723, 4724 | Affected account is a configured sensitive account | High | Medium | **High** | Control of a sensitive account is at stake. A reset by an admin may be legitimate. |
| DET-S-020 | 1.0 | Status change on a sensitive account | 4722, 4725, 4738, 4767 | Affected account is a configured sensitive account | Medium | Medium | **Medium** | Enabling, disabling, unlocking or editing a sensitive account deserves attention but is often routine. |
| DET-S-021 | 1.0 | Member added to a sensitive group | 4728, 4732, 4756 | Group is a configured sensitive group | High | Medium | **High** | Adds privileges. May be a normal admin task. |
| DET-S-022 | 1.0 | Member removed from a sensitive group | 4729, 4733 | Group is a configured sensitive group | Medium | Low | **Low** | Usually cleanup. Kept for audit visibility. |
| DET-S-023 | 1.0 | Computer account created or changed | 4741, 4742 | Any creation or change | Low | Low | **Low** | Rarely harmful on its own. Kept for visibility. |

### 3.2 Multi-event scenarios

| ID | Ver | Scenario | Events involved | Condition (proposed) | Impact | Threat | Severity | Reasoning |
|---|---|---|---|---|---|---|---|---|
| DET-S-024 | 1.0 | New account added to a sensitive group | 4720 then 4728, 4732 or 4756 | Same account, sensitive group, within 1 hour | High | High | **Critical** | A new account given privileged rights right away is a common backdoor pattern. |
| DET-S-025 | 1.0 | Temporary membership in a sensitive group | 4728, 4732 or 4756 then 4729 or 4733 | Same member and group, within 1 hour | High | Medium | **High** | Privileges were granted and removed quickly, which can hide misuse. |
| DET-S-026 | 1.0 | Password reset followed by account enabled | 4724 then 4722 | Same sensitive account, within 30 minutes | High | Medium | **High** | May indicate takeover of a dormant sensitive account. May also be a returning user. |
| DET-S-027 | 1.0 | Burst of account deletions | 4726 (repeated) | 5 or more deletions by the same initiating account within 10 minutes | High | Medium | **High** | Mass deletion is disruptive and can remove evidence. |

The window and threshold numbers are *proposed* defaults. They are configurable, and the owner confirms them.

---

## 4. Template references (proposed identifiers)

| Template | Identifier | Covers |
|---|---|---|
| Event Template | ET-SEC-ACCT-001 | Account Change (3001): events 4720, 4722-4726, 4738, 4741, 4742, 4767 |
| Event Template | ET-SEC-GROUP-001 | Group Management (3006): events 4728, 4729, 4732, 4733, 4756 |
| Pattern Map | PM-UC03-001 | Routes the events above to the Pattern Templates below |
| Pattern Template | PT-UC03-001 | 4720: direct detection and correlation signal |
| Pattern Template | PT-UC03-002 | 4726: direct detection and correlation signal |
| Pattern Template | PT-UC03-003 | 4723, 4724 on sensitive accounts: direct detection and correlation signal |
| Pattern Template | PT-UC03-004 | 4722, 4725, 4738, 4767 on sensitive accounts: direct detection and correlation signal |
| Pattern Template | PT-UC03-005 | 4728, 4732, 4756 on sensitive groups: direct detection and correlation signal |
| Pattern Template | PT-UC03-006 | 4729, 4733 on sensitive groups: direct detection and correlation signal |
| Pattern Template | PT-UC03-007 | 4741, 4742: direct detection |
| Correlation Map | CM-UC03-001 | Routes the signals above to the Correlation Templates below |
| Correlation Template | CT-UC03-001 | Sequence: account created then added to a sensitive group |
| Correlation Template | CT-UC03-002 | Sequence: added to then removed from a sensitive group |
| Correlation Template | CT-UC03-003 | Sequence: password reset then account enabled |
| Correlation Template | CT-UC03-004 | Threshold: repeated deletions by one initiating account |

| Scenario | Pattern Template | Correlation Template |
|---|---|---|
| DET-S-017 | PT-UC03-001 | N/A |
| DET-S-018 | PT-UC03-002 | N/A |
| DET-S-019 | PT-UC03-003 | N/A |
| DET-S-020 | PT-UC03-004 | N/A |
| DET-S-021 | PT-UC03-005 | N/A |
| DET-S-022 | PT-UC03-006 | N/A |
| DET-S-023 | PT-UC03-007 | N/A |
| DET-S-024 | PT-UC03-001, 005 | CT-UC03-001 |
| DET-S-025 | PT-UC03-005, 006 | CT-UC03-002 |
| DET-S-026 | PT-UC03-003, 004 | CT-UC03-003 |
| DET-S-027 | PT-UC03-002 | CT-UC03-004 |

Maps contain routing only and Templates contain the rules, as DET-007 to DET-009 and COR-005 require.

**OCSF mapping (Gate 3 reference, normalization architecture §6.1):** Account Change (3001): 4720→Create (1), 4722→Enable (2), 4723→Password Change (3), 4724→Password Reset (4), 4725→Disable (5), 4726→Delete (6), 4738/4742/4767→Other (99). Group Management (3006): 4728/4732/4756→Add User (3), 4729/4733→Remove User (4). `PM-UC03-001` routes both Event Templates. `PT-UC03-003/004` reference `sensitive_accounts`; `PT-UC03-005/006` reference `sensitive_groups` (mapping proposal §4.2-4.3).

---

## 5. MITRE ATT&CK mapping (proposed)

ATT&CK data version: **v20.1**. Mapping rules follow MIT-001 (state when a detection cannot be reliably mapped) and MIT-003 (record the data version).

| Scenario | Tactic | Technique | Confidence | Note |
|---|---|---|---|---|
| DET-S-017 | Persistence | T1136.001 Create Account: Local Account | Low to medium | Fits local accounts. A normal admin task looks the same. |
| DET-S-018 | None | Cannot be reliably mapped | n/a | Deletion alone does not point to one technique. |
| DET-S-019 | Persistence, Privilege Escalation | T1098 Account Manipulation | Low to medium | Best-fit candidate for changes to account credentials. |
| DET-S-020 | None | Cannot be reliably mapped | n/a | Status changes are too general. |
| DET-S-021 | Persistence, Privilege Escalation | T1098.007 Additional Local or Domain Groups | Medium | Direct fit for adding an account to groups. |
| DET-S-022 | None | Cannot be reliably mapped | n/a | Removal is usually cleanup. |
| DET-S-023 | None | Cannot be reliably mapped | n/a | Not enough to point to a technique. |
| DET-S-024 | Persistence, Privilege Escalation | T1136.001; T1098.007 | Medium | Account creation plus group addition. |
| DET-S-025 | Persistence, Privilege Escalation | T1098.007 | Low | Group change that was reversed. |
| DET-S-026 | Persistence, Privilege Escalation | T1098 Account Manipulation | Low | Best-fit candidate. |
| DET-S-027 | None | Cannot be reliably mapped | n/a | Mass deletion is not mapped here. |

---

## 6. Ownership and lifecycle

| Field | Value |
|---|---|
| Content owner | Detection content owner |
| Lifecycle status | Approved for Phase 1 MVP (2026-11-28) |
| Sign-off | Approved 2026-11-28 (B-1) - Severity, MITRE mapping, template identifiers, window and threshold values, sensitive account and group lists |

---

## 7. Traceability

| Item | Reference |
|---|---|
| Use case | UC-03 |
| MDR requirements | MDR-003, MDR-005, MDR-007 |
| Detection requirements | DET-005 to DET-010 |
| Correlation requirements (multi-event scenarios) | COR-001 to COR-006 |
| MITRE requirements | MIT-001, MIT-003 |
| UC-03 components | AGT-004, NRM-003, DET-006, RSK-001, INC-001, INC-002 |

| UC-03 rule | Covered by |
|---|---|
| Account creation, modification, deletion and status changes identifiable | DET-S-017 to DET-S-020 |
| Security group membership changes identifiable | DET-S-021, DET-S-022 |
| Sensitive accounts and groups get extra attention | DET-S-019 to DET-S-022, DET-S-024 to DET-S-026 |
| Affected account, initiating account and group included | All scenarios |
| Related events associated | Section 1.4, DET-S-024 to DET-S-027 |
| Traceable to supporting events | All scenarios |
