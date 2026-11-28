# DET-010 MVP OCSF Mapping & Detection-Content Configuration Proposal

**Status:** APPROVED - PHASE 1 MVP (2026-11-28). Gate 3 approved; B-1 catalog
sign-off recorded and B-4 resolved via accepted fallback.
**Purpose:** Unblock the blocking gaps B-2, B-3, B-4, B-5, B-6, B-7 and B-8 from the
UC catalog readiness review so the MVP detection scenario catalog and Gate 3
contracts can be authored.
**Release:** MVP (Windows 10/11) | **OCSF pin:** 1.3.0
**Inputs:** `docs/uc/DET-010_UC-01..06_scenario_catalog.md`,
`docs/architecture/MDR_Normalization_Architecture.md` §6.1,
`docs/architecture/MDR_Detection_Architecture.md` §5–8,
`docs/architecture/MDR_Correlation_Architecture.md`.

> Governance note: this document is a proposal only. It does **not** modify the
> approved Gate 2 architecture. Recommendations in §2 should be folded into
> `MDR_Normalization_Architecture.md` §6.1 by `@mdr-architect`; §3–§6 are Gate 3
> (`@mdr-contract`) inputs. Nothing here approves a gate.

---

## 1. Design Principles Used

1. **Detection Finding (2004) is the detection-engine output layer, not a
   normalization target.** Raw endpoint telemetry must never be normalized into
   `Detection Finding`; doing so would pre-empt the five-stage detection model and
   blur the Silver→Gold→finding boundary (`NRM-011`, `DET-005`).
2. **One OCSF class per Event Template.** Event Templates validate
   `class_uid` + `activity_ids` + required attributes. Where a catalog template
   currently spans several classes, split it (see §2.9).
3. **Prefer a real OCSF class over `unmapped` when a faithful class exists.**
   Use `unmapped` only where no class represents the telemetry faithfully
   (Defender malware alerts) — via the explicitly-identified-unmapped path
   (`NRM-004` AC8, `DET-001`).
4. **Windows extension.** `Windows Service Activity (201004)` is part of the OCSF
   `win` extension. Pin/enable the `win` extension at **v1.3.0** in the mapper
   registry alongside the core 1.3.0 pin.
5. **Never invent OCSF fields.** Source attributes without a class field go to
   `unmapped` and are read by Pattern Templates through declared source
   attributes.

All class/activity/state enums below were verified against the OCSF **1.3.0**
schema (schema.ocsf.io/1.3.0).

---

## 2. OCSF 1.3.0 Mapping Additions (resolves B-2, B-3, B-4)

### 2.1 UC-01 — Microsoft Defender malware events (1116–1119)

**Decision: explicitly-identified `unmapped`** (do **not** map to Detection
Finding 2004).

Rationale: Defender malware alerts are themselves "detections", but in this
platform the detection engine owns `DetectionFinding`. Mapping AV alerts to 2004
at normalization would double-detect and violate the layer boundary. No other
OCSF 1.3.0 class faithfully represents a Defender malware alert as raw telemetry.

| Event ID | Mapping | Marker |
| :--- | :--- | :--- |
| 1116 | `unmapped` (source channel `Microsoft-Windows-Windows Defender/Operational`) | `mapping_status=unmapped`, `unmapped_reason=no_ocsf_class` |
| 1117 | `unmapped` | same |
| 1118 | `unmapped` | same |
| 1119 | `unmapped` | same |

Declared source attributes (see §3) must be present for `ET-DEF-001` to evaluate
the event. `threat_key` is derived for correlation grouping (see §5.2).

*Documented alternative (not chosen for MVP):* map 1116 → `2004 Detection
Finding` activity `1 Create`, 1117/1118/1119 → `2004` activity `2 Update` with
`disposition_id` (3 Quarantined / 13 Uncorrected / 13 Uncorrected). Rejected
because it produces findings at the normalization layer.

### 2.2 UC-05 — Defender protection changes (5000–5013)

**Decision: map to `Device Config State Change (5019)`** — "state changes that
impact the security of the device" (activity `1 Log`; `state_id` 1 Disabled /
2 Enabled; `security_level_id` / `prev_security_states` available).

| Event ID | activity_id | state_id | Other fields |
| :--- | :--- | :--- | :--- |
| 5000 enabled | 1 Log | 2 Enabled | `security_level_id` from event if available |
| 5001 disabled | 1 Log | 1 Disabled | — |
| 5004 config changed | 1 Log | 99 Other | `state_name="ConfigurationChanged"`; raw setting/value in `unmapped.defender.*` |
| 5007 config changed | 1 Log | 99 Other | same |
| 5010–5012 (TBD) | 1 Log | 99 Other | raw fields in `unmapped.defender.*` until meaning confirmed (§5.1) |
| 5013 tamper blocked | 1 Log | (unchanged / 99 Other) | `action_id=2 Denied`, `disposition_id=2 Blocked`, `status_id=2 Failure` |

- `device` is **required** by 5019; populate from the envelope `device`.
- "Weakening" is **not** decided by normalization; it is evaluated by
  `PT-UC05-003` against `defender_weakening_criteria` (§4.7) over
  `unmapped.defender.*` and `security_states`/`security_level_id`.
- 5013 must never set `state_id=1` (Disabled): it reports a **blocked** attempt,
  not a successful disable.

### 2.3 UC-04 — Services (4697 Security, 7045 System)

**Decision: map both to `Windows Service Activity (201004)` activity `1 Create`**
(OCSF `win` extension). This is a direct, faithful fit — far better than the
current "Scheduled Job Activity (1006)" catch-all.

| Event ID | class_uid | activity_id | Notes |
| :--- | :--- | :--- | :--- |
| 4697 | 201004 | 1 Create | Security log; has `SubjectUserSid` → `actor.user`; service name/image in `win_service` |
| 7045 | 201004 | 1 Create | System log; often no actor; `ServiceName`, `ImagePath`, `ServiceType`, `StartType` in `win_service` |

`ET-WIN-SVC-001` must accept both and treat `actor.user` as optional (7045). Both
share `activity_id=1`, so one template covers both with an optional-actor rule.

### 2.4 UC-04 — Scheduled tasks (4698, 4700, 4701, 4702)

**Decision: map to `Scheduled Job Activity (1006)`.**

| Event ID | activity_id |
| :--- | :--- |
| 4698 created | 1 Create |
| 4700 enabled | 4 Enable |
| 4701 disabled | 5 Disable |
| 4702 updated | 2 Update |

Populate the `job` object (`job.name`, `job.file.path`, `job.run_as_user`,
`job.triggers`) from the task XML fields.

### 2.5 UC-04 — Process creation (4688)

**Decision: map to `Process Activity (1007)` activity `1 Launch`.**
`process` (path, cmd_line, pid, parent), `actor.user`, `device` populated.

### 2.6 UC-02 — Authentication, privileges, lockout

| Event ID | class_uid | activity_id | status / notes |
| :--- | :--- | :--- | :--- |
| 4624 success | 3002 Authentication | 1 Logon | `status_id=1 Success` |
| 4625 failure | 3002 Authentication | 1 Logon | `status_id=2 Failure`; failure code in `status_code` |
| 4648 explicit creds | 3002 Authentication | 1 Logon | logon type / explicit-cred indicator in `unmapped.windows.*` |
| 4672 privileges | 3003 Authorize Session | 1 Assign Privileges | `privileges[]` from `PrivilegeList` |
| 4740 lockout | 3001 Account Change | 9 Lock | `user` = target account |

### 2.7 UC-03 — Account and group changes

| Event ID | class_uid | activity_id | Notes |
| :--- | :--- | :--- | :--- |
| 4720 created | 3001 Account Change | 1 Create | |
| 4722 enabled | 3001 Account Change | 2 Enable | |
| 4723 pwd change | 3001 Account Change | 3 Password Change | |
| 4724 pwd reset | 3001 Account Change | 4 Password Reset | |
| 4725 disabled | 3001 Account Change | 5 Disable | |
| 4726 deleted | 3001 Account Change | 6 Delete | |
| 4738 changed | 3001 Account Change | 99 Other | `activity_name="UserAccountChanged"` (no generic modify enum) |
| 4741 computer created | 3001 Account Change | 1 Create | target = computer account |
| 4742 computer changed | 3001 Account Change | 99 Other | `activity_name="ComputerAccountChanged"` |
| 4767 unlocked | 3001 Account Change | 99 Other | `activity_name="AccountUnlocked"` (no Unlock enum) |
| 4728 / 4732 / 4756 add member | 3006 Group Management | 3 Add User | `group`, `user` |
| 4729 / 4733 remove member | 3006 Group Management | 4 Remove User | `group`, `user` |

`user` = affected account, `actor.user` = initiating account, `group` = target
group. These map cleanly to the UC-03 detection fields.

### 2.8 UC-06 — Security log cleared (1102)

| Event ID | class_uid | activity_id | Notes |
| :--- | :--- | :--- | :--- |
| 1102 | 1008 Event Log Activity | 1 Clear | `log_name="Security"`, `log_provider="Microsoft-Windows-Security-Auditing"`, `log_type_id=1 OS`, `actor.user` |

### 2.9 Event Template class-coverage impact (catalog adjustment)

The current catalog Event Templates assume one template can span multiple OCSF
classes. Under "one class per Event Template", these must split. Proposed
split (old ID retained where the class is unchanged):

| Current template | Classes in scope | Proposed split |
| :--- | :--- | :--- |
| `ET-SEC-AUTH-001` | 3002, 3003, 3001 | `ET-SEC-LOGON-001` (3002: 4624/4625/4648), `ET-SEC-PRIV-001` (3003: 4672), `ET-SEC-LOCK-001` (3001: 4740) |
| `ET-SEC-ACCT-001` | 3001, 3006 | `ET-SEC-ACCT-001` (3001: 4720–4726, 4738, 4741, 4742, 4767), `ET-SEC-GROUP-001` (3006: 4728/4729/4732/4733/4756) |
| `ET-WIN-PERSIST-001` | 1007, 201004, 1006 | `ET-WIN-SVC-001` (201004: 4697/7045), `ET-WIN-TASK-001` (1006: 4698/4700/4701/4702), `ET-WIN-PROC-001` (1007: 4688) |
| `ET-DEF-001` | unmapped (Defender malware) | unchanged |
| `ET-DEF-002` | 5019 | unchanged |
| `ET-SEC-AUDIT-001` | 1008 | unchanged |

Pattern Maps and Correlation Maps are routing-only and only need their
`event_template_id` references updated; Pattern/Correlation Template logic is
unchanged. **Gate 3 decision:** if the Event Template contract instead supports a
`class_uids[]` array, the splits are unnecessary — recommend single-class for
validation simplicity.

### 2.10 Recommended additions to Normalization Architecture §6.1

```text
| Defender malware alerts (1116-1119) | Explicitly-unmapped (no OCSF class) |
| Defender protection changes (5000-5013) | Device Config State Change (5019) |
| Service installed (4697, 7045) | Windows Service Activity (201004, win ext) |
| Scheduled tasks (4698, 4700-4702) | Scheduled Job Activity (1006) |
| Account changes (4720-4726, 4738, 4741-4742, 4767) | Account Change (3001) |
| Group membership (4728/4729/4732/4733/4756) | Group Management (3006) |
| Privileges assigned (4672) | Authorize Session (3003) |
| Security log cleared (1102) | Event Log Activity (1008) |
```

---

## 3. Declared Unmapped Source-Attribute Schema (Defender malware)

`ET-DEF-001` declares `mapping_status=unmapped` and requires these source
attributes (read by Pattern Templates from `unmapped.defender.*`):

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "DefenderUnmappedAttributes",
  "type": "object",
  "required": ["event_id", "threat_name", "severity", "action", "action_success"],
  "properties": {
    "event_id":        { "enum": [1116, 1117, 1118, 1119] },
    "threat_name":     { "type": "string", "minLength": 1 },
    "threat_id":       { "type": "string" },
    "signature_id":    { "type": "string" },
    "severity":        { "enum": ["Low", "Moderate", "High", "Severe", "Unknown"] },
    "action":          { "type": "string" },
    "action_success":  { "type": "boolean" },
    "remediation_status": { "enum": ["succeeded", "failed", "critically_failed", "unknown"] },
    "file_path":       { "type": "string" },
    "process_path":    { "type": "string" },
    "user":            { "type": "string" },
    "detection_source":{ "type": "string" }
  },
  "additionalProperties": true
}
```

Mapping rules (to be stated in the Gold fixture contract):

- 1116 → `remediation_status=unknown`
- 1117 → `remediation_status=succeeded`, `action_success=true`
- 1118 → `remediation_status=failed`, `action_success=false`
- 1119 → `remediation_status=critically_failed`, `action_success=false`

---

## 4. Detection-Content Configuration Schemas (resolves B-5)

All configuration is tenant-scoped, versioned, validated before activation
(`SEC-006`), and referenced by Pattern Templates via `config_ref`.

### 4.1 Common envelope

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "DetectionContentConfig",
  "type": "object",
  "required": ["config_id", "config_type", "version", "tenant_id", "status", "payload"],
  "properties": {
    "config_id":   { "type": "string" },
    "config_type": {
      "enum": [
        "sensitive_accounts",
        "sensitive_groups",
        "expected_privileged_accounts",
        "suspicious_service_conditions",
        "suspicious_task_conditions",
        "defender_weakening_criteria"
      ]
    },
    "version":        { "type": "string" },
    "tenant_id":      { "type": "string" },
    "status":         { "enum": ["draft", "testing", "active", "deprecated"] },
    "effective_from": { "type": "string", "format": "date-time" },
    "payload":        { "type": "object" }
  }
}
```

### 4.2 `sensitive_accounts` (DET-S-019, DET-S-020, DET-S-026)

```json
{
  "accounts": [
    { "match_type": "sid",   "value": "S-1-5-21-...-500" },
    { "match_type": "name",  "domain": "CONTOSO", "value": "Administrator" },
    { "match_type": "upn",   "value": "svc-admin@contoso.com" },
    { "match_type": "regex", "value": "^svc-.*$" }
  ]
}
```

`match_type` ∈ `sid | name | upn | regex`. `regex` is anchored, length-bounded and
evaluated by the approved RE2-safe operator only.

### 4.3 `sensitive_groups` (DET-S-021, DET-S-022, DET-S-024, DET-S-025)

```json
{
  "groups": [
    { "match_type": "well_known", "value": "BUILTIN\\Administrators" },
    { "match_type": "sid",        "value": "S-1-5-32-544" },
    { "match_type": "rid",        "domain_sid": "S-1-5-21-...", "value": 512 },
    { "match_type": "name",       "domain": "CONTOSO", "value": "Domain Admins" }
  ]
}
```

`match_type` ∈ `well_known | sid | rid | name`. Includes default well-known
sensitive groups (Administrators, Domain Admins, Enterprise Admins, Schema
Admins, Account Operators, Backup Operators, etc.).

### 4.4 `expected_privileged_accounts` (DET-S-010)

```json
{
  "accounts": [
    { "match_type": "name", "domain": "CONTOSO", "value": "admin-jdoe" },
    { "match_type": "sid",  "value": "S-1-5-21-...-1105" }
  ],
  "treat_unknown_as_unexpected": true
}
```

### 4.5 `suspicious_service_conditions` (DET-S-028, DET-S-031, DET-S-033, DET-S-034)

```json
{
  "match_mode": "any",
  "conditions": [
    { "field": "win_service.image_path", "operator": "regex", "value": "(?i)\\\\(Temp|Downloads|Public)\\\\" },
    { "field": "win_service.image_path", "operator": "not_in_allowlist", "value_ref": "approved_service_paths" },
    { "field": "win_service.start_type", "operator": "in", "value": ["auto"] },
    { "field": "actor.user.name", "operator": "not_in", "value": ["SYSTEM", "TrustedInstaller"] },
    { "field": "win_service.image_path", "operator": "unsigned", "value": true }
  ],
  "allowlists": {
    "approved_service_paths": ["C:\\\\Windows\\\\System32\\\\", "C:\\\\Program Files\\\\"]
  }
}
```

### 4.6 `suspicious_task_conditions` (DET-S-029, DET-S-030, DET-S-032, DET-S-033)

```json
{
  "match_mode": "any",
  "conditions": [
    { "field": "job.file.path", "operator": "regex", "value": "(?i)\\\\(AppData|Temp|Public)\\\\" },
    { "field": "job.file.path", "operator": "not_in_allowlist", "value_ref": "approved_task_paths" },
    { "field": "job.run_as_user", "operator": "not_in", "value": ["SYSTEM"] },
    { "field": "job.hidden", "operator": "equals", "value": true }
  ],
  "allowlists": {
    "approved_task_paths": ["C:\\\\Windows\\\\System32\\\\"]
  }
}
```

### 4.7 `defender_weakening_criteria` (DET-S-036, DET-S-037, DET-S-038)

```json
{
  "match_mode": "any",
  "conditions": [
    { "field": "unmapped.defender.setting", "operator": "in",
      "value": ["RealTimeProtection", "CloudDeliveredProtection", "TamperProtection", "BehaviorMonitoring", "NetworkProtection"] },
    { "field": "unmapped.defender.new_value", "operator": "in", "value": ["disabled", "off", "0", "false"] },
    { "field": "unmapped.defender.exclusion_added", "operator": "equals", "value": true }
  ],
  "severity_by_condition": {
    "TamperProtection": "High",
    "RealTimeProtection": "High",
    "default": "Medium"
  }
}
```

### 4.8 Required operator registry (ties to N-9 / SEC-006)

`equals`, `not_equals`, `in`, `not_in`, `contains`, `startswith`, `endswith`,
`exists`, `gt`, `gte`, `lt`, `lte`, `regex` (anchored, bounded, RE2-safe),
`cidr`, `not_in_allowlist`, `unsigned`. Any condition using an unregistered
operator fails validation and the content is rejected (never silently ignored).

---

## 5. Resolutions for Remaining Blocking Items

### 5.1 B-4 — Defender 5010–5012 meaning

- **Status: RESOLVED — fallback accepted (2026-11-28).** The detection content
  owner accepted the fallback rather than confirming per-ID meanings.
- **Action:** detection content owner confirms the meaning of 5010/5011/5012 from
  Microsoft documentation before Gate 3.
- **Fallback if unresolved:** still map to `5019` activity `1 Log`, `state_id=99
  Other`, raw fields in `unmapped.defender.*`; keep `PT-UC05-002` / `DET-S-036`
  **inactive** (not activated) for MVP while events remain captured. Do not guess
  disable semantics.
- **Recorded decision (MVP):** events 5010/5011/5012 remain mapped to `5019`
  activity `1 Log`, `state_id=99 Other`; raw fields preserved in
  `unmapped.defender.*`; `PT-UC05-002` / `DET-S-036` stay **inactive** and are not
  part of MVP activation. Events continue to be captured for later analysis. This
  decision may be revisited when per-ID meanings are confirmed.

### 5.2 B-6 — "threat" correlation key

- Normalization derives `pipeline_context.correlation_keys.threat_key` from
  `unmapped.defender.threat_name` (fallback `threat_id`), normalized
  case-insensitively.
- For OCSF-mapped events, the equivalent is `ocsf_event.malware[].name` (or
  `malware[].uid`).
- `CorrelationTemplate.group_by_keys` may reference `threat_key` in addition to
  `tenant_id`, `device_id`, `account`, `source`.
- `DetectionFinding` carries `threat_key` (see §5.5) so cross-scenario logic can
  reason about it.

### 5.3 B-7 — Cross-scenario routing (DET-S-047)

Correlation Map routing must support severity-filtered cross-scenario signals:

```json
{
  "correlation_map_id": "CM-UC06-002",
  "routes": [
    { "source": { "pattern_template_ids": ["PT-UC06-001"] },
      "target_correlation_template_ids": ["CT-UC06-001", "CT-UC06-002", "CT-UC06-003"] },
    { "source": { "signal_filter": { "severity_ids": [4, 5] } },
      "match": "any",
      "target_correlation_template_ids": ["CT-UC06-003"] }
  ]
}
```

- Pattern Templates emit `correlation_signals[]` each tagged with the scenario
  `severity_id`; direct detections are also published as findings.
- `CT-UC06-003` groups by `tenant_id` + `device_id` and requires a `severity_id ∈
  {4,5}` signal followed by a 1102 signal within 1 hour.
- Contract must define `signal_filter` (by `severity_ids`, optionally
  `pattern_template_ids`, `scenario_ids`) on the Correlation Map.

### 5.4 B-8 — DET-S-006 "remediation status update" without mutating findings

Findings are immutable (`NRM-011`). Resolve as follows:

- DET-S-006 emits a **new** `DetectionFinding` with
  `origin_type="correlated_sequence"`, `related_finding_ids=[<DET-S-001 finding>]`,
  and `pipeline_context.remediation = { status: "succeeded", action, source_event_ids }`.
- The original DET-S-001 finding is never modified.
- `DetectionFinding` contract gains (all inside `pipeline_context`, never
  `ocsf_event`): `related_finding_ids[]`, `remediation_status`
  (`succeeded|failed|critically_failed|unknown`), `threat_key`.
- Incident Builder consolidates the related findings; the console shows the latest
  remediation status from the related finding.

### 5.5 DetectionFinding additive fields (non-breaking, Phase 1)

Add to the `DetectionFinding` interface (architecture §8):

```text
pipeline_context.threat_key            string|null
pipeline_context.remediation_status    enum|null
pipeline_context.related_finding_ids   string[]
```

These are additive and do not change existing fields.

---

## 6. Catalog Impact Summary

| Catalog | Change needed |
| :--- | :--- |
| UC-01 | `ET-DEF-001` declared unmapped + §3 attributes; add `threat_key` grouping |
| UC-02 | Split `ET-SEC-AUTH-001` → LOGON/PRIV/LOCK; add config refs for expected privileged accounts |
| UC-03 | Split `ET-SEC-ACCT-001` → ACCT/GROUP; reference `sensitive_accounts`/`sensitive_groups`; resolve 4738/4742/4767 as `99 Other` |
| UC-04 | Split `ET-WIN-PERSIST-001` → SVC/TASK/PROC; 4697/7045 → 201004; reference service/task condition configs |
| UC-05 | `ET-DEF-002` → 5019; reference `defender_weakening_criteria`; 5013 as blocked (not disabled) |
| UC-06 | `ET-SEC-AUDIT-001` → 1008; `CM-UC06-002` cross-scenario severity routing (§5.3) |

---

## 7. Open Items Requiring Owner Decisions

1. ~~**B-1 (blocking):** detection content owner sign-off on all six catalogs
   (severity, MITRE v20.1, template IDs, windows/thresholds).~~
   **RESOLVED (2026-11-28):** detection content owner sign-off recorded on all six
   UC catalogs; catalogs marked `APPROVED - PHASE 1 MVP`.
2. **Event Template cardinality:** single `class_uid` (recommended → split) vs
   `class_uids[]` array (no split).
3. ~~**5010–5012 meaning** (or scope DET-S-036 out of MVP activation).~~
   **RESOLVED (2026-11-28):** fallback accepted — coarse `5019` mapping retained,
   `PT-UC05-002` / `DET-S-036` scoped out of MVP activation (§5.1).
4. **Windows extension enablement:** confirm `win` v1.3.0 in mapper registry and
   `metadata` extension recording.
5. **Config ownership:** who authors/approves the six tenant config objects, and
   their default seed values (well-known sensitive groups etc.).

## 8. Recommended Next Steps

1. `@mdr-architect`: fold §2.10 mapping rows into `MDR_Normalization_Architecture`
   §6.1 and record the unmapped-vs-201004/5019 decisions (Gate 2 amendment, no
   new ADR needed unless the Event Template cardinality changes).
2. Detection content owner: sign off catalogs (B-1). B-4 is resolved (fallback
   accepted 2026-11-28; see §5.1).
3. `@mdr-contract` (Gate 3): author Event Template / Pattern / Correlation /
   DetectionFinding / config schemas and golden fixtures using §2–§5.
4. Validate fixtures: one mapped + one unmapped (Defender) + one invalid per
   Event Template; one sequence and one threshold fixture per Correlation
   Template, including a late/out-of-order and a duplicate case.
5. Mark contracts `PROPOSED - AWAITING CONTRACT APPROVAL`, then `/contract approve MVP`.
