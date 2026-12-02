# MDR Endpoint Agent & Backend Gateway — Incremental Implementation Plan (Phase 1 MVP)

Status: APPROVED GATES - READY FOR IMPLEMENTATION (MVP)
Owners: `@windows-endpoint-agent` (agent), `@backend-engineer` (gateway)
Scope: Phase 1 Windows MVP only; Phase 2+ seams preserved, deferred items in §9.
Gates: Gate 1 (AGT, BKD), Gate 2 (`AGT_Windows_Endpoint_Agent_Architecture.md`,
`MDR_Backend_Gateway_Architecture.md`, ADR-0002/0003/0004/0026/0028), Gate 3
(`contracts/agent/*`, `contracts/silver/*`, `contracts/messaging/*`,
`contracts/iam/agent-enrollment-credential.schema.json`) are APPROVED.

This plan defines the milestone-driven sequence (`H0`–`H8`) for the Windows
Endpoint Agent (Rust) and the Backend Ingestion & Control Gateway. It corrects
prior divergences: canonical stream names, broker envelope, registration
transport split, ADR-0003 buffering, and the omitted health/continuity/resource
governance scope.

---

## 0. Cross-Cutting Rules (apply to every milestone)

- **Registration transport is split.** Enrollment/registration is an over-TLS
  request/response to the Ingestion/Gateway (not a WebSocket frame; the
  `agentFrameType` enum has no registration value). WebSocket session auth
  happens after registration using the issued credential. Registration uses
  `contracts/agent/agent-registration-request.schema.json`,
  `contracts/agent/agent-registration-response.schema.json`,
  `contracts/iam/agent-enrollment-credential.schema.json`.
- **All transport frames** conform to `contracts/agent/agent-ws-frame.schema.json`
  (`frame_version`, `frame_type`, `seq`, `sent_at`, `trace_id`, `idempotency_key`).
  Frame types: `telemetry_batch`, `ack`, `policy_update`, `command`,
  `command_result`, `heartbeat`, `health_report`.
- **All telemetry payloads** conform to
  `contracts/silver/silver-envelope.schema.json` (includes `silver_version`,
  `priority`, `source_provenance`, `trace_id`, `idempotency_key`).
- **All broker messages** are wrapped in
  `contracts/messaging/messaging-envelope.schema.json` before publish.
- **Canonical logical streams** (`contracts/common/definitions.schema.json`
  `streamName`): ingestion = `mdr.silver.ingest`; failures = `mdr.dlq`.
  Partition key = `{tenant_id}:{device_id}`.
- **Idempotency key format** (gateway §6):
  `{tenant_id}:{event_id}:{stage}:{rule_version}`; ingestion stage = `ingest`.
  Retries MUST reuse the same key; brokers/agent evict only acknowledged items.
- **Schema version handling:** reject unsupported `frame_version`,
  `silver_version`, or `policy_version` explicitly; never silently coerce.
- **Tenant isolation / untrusted input:** derive `tenant_id` from verified
  registration/credential claims; never trust payload `tenant_id`; log no
  secrets (enrollment token, credentials).
- **UTC everywhere**; distinguish endpoint `event_time`/`collection_time`.
- **Contract paths:** each milestone lists the exact schemas it consumes.

---

## 1. Implementation Milestones (`H0` – `H8`)

### H0 — Communication Foundation
**Backend Gateway**
- TLS WebSocket (WSS) server for bi-directional control and telemetry sessions;
  trust bootstrap per ADR-0026 (self-signed MVP cert provisioned/pinned at install).
- Connection lifecycle: connect, graceful close, idle timeout, abrupt-drop detect,
  active session registry, heartbeat supervision.
- Validate every inbound frame against `agent-ws-frame`; reject unsupported
  `frame_version`.
**Agent**
- Windows Service skeleton (`SERVICE_WIN32_OWN_PROCESS`) with SCM start/stop/shutdown.
- Outbound WSS client with certificate validation against provisioned trust anchor.
- Exponential-backoff + jitter reconnect; preserve buffered state across reconnect.
- `heartbeat` frame (`state`, `uptime_seconds`, optional `policy_version`,
  `buffer_queued_events`, `last_event_at`).
**Tests:** connection lifecycle, reconnect, heartbeat supervision, bad-version reject.
**Contracts:** `agent-ws-frame`, `common/definitions`.
**Req:** AGT-002, AGT-007; BKD-001, BKD-006, BKD-009.
**Acceptance:** Agent runs as a Windows service, establishes WSS, emits heartbeats,
and reconnects automatically after drops.

---

### H1 — Registration, Enrollment & Credential Management
**Backend Gateway (registration endpoint + WS auth)**
- Over-TLS registration request/response; validate one-time/limited-use enrollment
  token; reject invalid, expired, revoked, or already-consumed tokens.
- Server generates `agent_id`/`device_id`; bind tenant; issue agent-specific
  credential; return current `policy_version`.
- Idempotent device/agent upsert; re-registration reconciles by device identity
  (`machine_guid`/`instance_id`), never duplicates.
- WS session auth using issued credential; bind session to verified
  `tenant_id`/`agent_id`; reject query-string secrets; terminate on revocation.
**Agent**
- Accept enrollment token via secure install/config; never log it.
- Registration request carries `device_fingerprint` (`machine_id`, `machine_guid`,
  `instance_id`), `agent_version`, `capabilities`, and initial `device_profile`.
- Persist issued credential in the encrypted credential store (AES-256-GCM, data
  key protected by Windows DPAPI/CNG; ADR-0004).
- Support credential renewal/rotation with overlap window; re-registration on
  reinstall/renewal; backoff on failure (no tight loops).
**Tests:** valid/invalid/expired/consumed/cross-tenant tokens; idempotent
re-registration; credential rotation overlap.
**Contracts:** `agent-registration-request`, `agent-registration-response`,
`agent-enrollment-credential`, `agent-ws-frame`.
**Req:** AGT-006; BKD-001, BKD-002, BKD-004.
**Acceptance:** Only validly enrolled, tenant-scoped agents establish authorized
sessions; re-registration never duplicates identity.

---

### H2 — Device Profile Collection & Reconciliation
**Agent**
- Collect initial profile (`hostname`, `os` type/version/arch, IP/MAC, hardware
  where available, `domain`, `machine_sid`); initial snapshot is sent **in the
  registration request** (arch §5.3).
- Runtime refresh with change detection; coalesce rapid changes; emit
  `update_mode = "delta"` with `changed_fields` (or `snapshot`), monotonic
  `profile_version`, `observed_at`.
- Missing attributes never block registration/collection (AGT-003 AC7).
**Backend Gateway**
- Validate against `device-profile`; associate with authenticated tenant/agent/device.
- Persist latest profile in PostgreSQL inventory (`mdr.devices`) and cache hot
  reads in Redis; idempotent upsert; reconcile re-registration by identity.
**Tests:** initial snapshot, delta coalescing, restart without duplicates, missing attributes.
**Contracts:** `device-profile`, `agent-registration-request`.
**Req:** AGT-003; BKD-003.
**Acceptance:** Backend holds accurate latest profile; no duplicate profiles on reconnect/re-register.

---

### H3 — Policy Distribution (Integrity + Atomic Apply)
**Backend Gateway**
- Deliver tenant/agent-scoped `agent-policy-update` (`collection_policy`,
  `buffering_policy`, `transport_policy`, `content_hash`, `signature`,
  `policy_version`); track per-agent applied version; process acknowledgements.
**Agent**
- Validate schema, integrity (`content_hash`/`signature`), and supported settings.
- Apply atomically without restart; on invalid/incompatible, reject and retain
  previous working policy.
- Emit ack (`applied` | `rejected` with `error_code` and `policy_version`);
  idempotent on `policy_version`.
**Tests:** valid apply, integrity failure, invalid reject retains previous,
version idempotency.
**Contracts:** `agent-policy-update`, `agent-ack`, `agent-ws-frame`.
**Req:** AGT-010; BKD-007.
**Acceptance:** Dynamic policy application is atomic, verified, acknowledged, and
never destabilizes the service.

---

### H4 — Process Collection → Silver (Serializer + Envelope + Quarantine)
**Agent**
- Collect process start/stop and baseline snapshots per policy.
- Enrich Bronze attributes with tenant/agent/device metadata, UTC `event_time`.
- Canonical Silver serializer with `silver_version`; validate before emit.
**Backend Gateway**
- Validate Silver against `silver-envelope`; retain `raw_ref`/`bronze_ref`.
- Wrap accepted events in `messaging-envelope` (`schema_ref` = Silver schema,
  `idempotency_key` per rule, `partition_key = {tenant_id}:{device_id}`) and
  publish to `mdr.silver.ingest`.
- Invalid events: reject with failure class; quarantine/DLQ to `mdr.dlq`
  (`contracts/pipeline/dlq-envelope.schema.json` family) — never silently drop.
**Tests:** schema reject/quarantine, envelope fields, stream routing, idempotent replay.
**Contracts:** `silver-envelope`, `messaging-envelope`, DLQ envelope.
**Req:** AGT-004; BKD-005, BKD-009.
**Acceptance:** Valid Silver process events reach `mdr.silver.ingest` with verified
identity, UTC times, envelope and partition key; invalid events quarantined.

---

### H5 — ETW Collection
**Agent**
- Manage ETW sessions (`StartTrace`/`OpenTrace`/`ControlTrace`) for configured
  providers (e.g. Kernel Process, DNS, Threat-Intelligence); clean up stale/orphaned
  sessions on startup.
- Decode TDH payloads into Silver envelopes; automated collector recovery + health counters.
**Backend Gateway**
- Same validation/envelope/route/quarantine path as H4 to `mdr.silver.ingest`.
**Tests:** collector error recovery, malformed event handling, stale-session cleanup.
**Contracts:** `silver-envelope`, `messaging-envelope`, `agent-health-report` (status).
**Req:** AGT-004, AGT-015; BKD-005.
**Acceptance:** Configured ETW events reach backend reliably; recovery on session errors.

---

### H6 — Windows Event Log + Defender/PowerShell + Continuity
**Agent**
- Subscribe to `Security`, `Sysmon`, `PowerShell` (incl. script block), `System`,
  and `Microsoft-Windows-Windows Defender/Operational` via `wevtapi` XPath.
- Decode Event XML preserving channel, provider, EventID, RecordID, UTC times.
- Persist Event Log bookmarks atomically to disk; resume from persisted position;
  record unrecoverable gaps (`collection_gaps` with range + reason).
**Backend Gateway**
- Same validation/envelope/route/quarantine path to `mdr.silver.ingest`.
**Tests:** restart continuity via bookmarks, gap reporting, Defender/PowerShell decode.
**Contracts:** `silver-envelope`, `messaging-envelope`, `agent-health-report`.
**Req:** AGT-004, AGT-015; BKD-005.
**Acceptance:** Configured channels reach backend without unintended loss across
restarts; gaps recorded and reported.

---

### H7 — Priority Buffering & Forwarding (ADR-0003)
**Agent**
- SQLite WAL buffer (`events` table with `priority` column + partial indexes) and
  per-priority in-memory `Notify` signals; event-driven `sleep_until` scheduler,
  no busy polling.
- At-rest encryption: AES-256-GCM for payload columns/blobs, data key protected by
  DPAPI/CNG; DB file ACL-protected.
- Priority rules (`P0`/`P1`/`P2`) from policy; `P0` + correlation-critical bypass
  batching. `P1`/`P2` batch by count/interval with `zstd` compression.
- Bounds: default 500 MB or 72 h (configurable 100 MB–2 GB); separate priority
  classes; `P0` never starved. Eviction follows configured policy and **records
  every dropped event** (no silent discard).
- Latency targets: `P1` ≤ 60 s p99, `P2` ≤ 10 min p99 (configurable in bounds);
  max reporting delay ≤ shortest active correlation window.
- Advance spool offsets **only** on backend ack (`ack-before-delete`); retries
  reuse idempotency keys; permanent failures to local DLQ with health signal.
**Backend Gateway**
- Accept `telemetry_batch` (`batch_id`, `priority`, events); validate batch and
  per-event schemas; publish accepted events; return `ack` with
  `accepted`/`rejected`/`retry` and per-item lists (`failure_class`,
  `retry_after_seconds`, `dlq_ref`).
**Tests:** priority bypass, offline spool flush on reconnect, quota overflow with
recorded drops, duplicate batch replay, ack-before-delete.
**Contracts:** `agent-ws-frame`, `silver-envelope`, `agent-ack`,
`agent-policy-update`, `messaging-envelope`.
**Req:** AGT-008, AGT-009, AGT-013; BKD-009.
**Acceptance:** P0/correlation-critical bypass batching; P1/P2 follow policy;
acknowledged batches never duplicate or lose events; drops are recorded.

---

### H8 — Health, Resource Governance & Installation Protection
**Agent**
- `health_report` frames: `state`, `uptime_seconds`, `policy_version`,
  `collector_status[]` (incl. `last_processed_position`), `collection_gaps[]`,
  `clock_drift_ms`, `buffer` state, `last_successful_transmission_at`.
- `agent-resource-metrics` at the policy-configured interval (CPU/memory/disk,
  observed time, availability markers).
- Resource governor + adaptive thresholds (CPU/memory/disk/battery/network) per
  policy: defer/reduce non-critical collection/bulk transmission; P0 unaffected;
  resume on recovery (AGT-014).
- Fail-passive mode (preserve buffered data, report diagnostics) and graceful
  shutdown buffer flush.
- Service/installation protection: least-privilege service identity, ACLs on
  install dir (`SYSTEM`/`Administrators`/service SID), tamper/termination reporting
  (AGT-012).
- Remote-command dispatcher seams only, feature-gated off; no execution in MVP (AGT-011).
**Backend Gateway**
- Validate/persist `health_report`/`agent-resource-metrics` (PostgreSQL
  partitioned `mdr.agent_health_reports`); surface agent connection/health state
  (BKD-006, BKD-010).
**Tests:** health/continuity reporting, clock drift, adaptive throttling, fail-passive,
graceful shutdown, tamper reporting, command seam disabled.
**Contracts:** `agent-health-report`, `agent-resource-metrics`, `agent-ws-frame`,
`agent-command` (seam).
**Req:** AGT-005, AGT-012, AGT-014, AGT-015; BKD-006, BKD-010.
**Acceptance:** Health, continuity, and resource state are reported and persisted;
resource pressure degrades only non-critical work; service cannot be trivially stopped/tampered.

---

## 2. Summary Dependency Flow

```text
H0 (WSS & Service Skeleton; heartbeat)
 └──► H1 (Registration REST + WS auth + credentials)
       └──► H2 (Device Profile snapshot/delta + reconciliation)
             └──► H3 (Policy integrity + atomic apply)
                   └──► H4 (Process -> Silver serializer -> mdr.silver.ingest + quarantine)
                         └──► H5 (ETW -> Silver)
                               └──► H6 (Event Log + Defender/PowerShell + bookmarks/gaps)
                                     └──► H7 (Priority buffer + acks + DLQ, ADR-0003)
                                           └──► H8 (Health + resource governance + protection)
```

Note (intentional reorder vs arch §18): transport/registration/profile/policy are
built before collectors so early telemetry already has identity, policy, and the
broker envelope. To avoid non-durable forwarding before H7, land a minimal buffer
stub at H4 (persist-then-forward), replaced by the full SQLite lane buffer in H7.

---

## 3. Contract → Milestone Map

| Contract | Milestone(s) |
|---|---|
| `contracts/agent/agent-ws-frame.schema.json` | H0, H3, H5, H7, H8 |
| `contracts/agent/agent-registration-request|response.schema.json` | H1, H2 |
| `contracts/iam/agent-enrollment-credential.schema.json` | H1 |
| `contracts/agent/device-profile.schema.json` | H1, H2 |
| `contracts/agent/agent-policy-update.schema.json` | H3, H7 |
| `contracts/agent/agent-ack.schema.json` | H3, H7 |
| `contracts/agent/agent-health-report.schema.json` | H5, H6, H8 |
| `contracts/agent/agent-resource-metrics.schema.json` | H8 |
| `contracts/agent/agent-command.schema.json` | H8 (seam only) |
| `contracts/silver/silver-envelope.schema.json` | H4, H5, H6, H7 |
| `contracts/messaging/messaging-envelope.schema.json` | H4, H5, H6, H7 |
| `contracts/pipeline/dlq-envelope.schema.json` (DLQ family) | H4, H5, H6, H7 |
| `contracts/common/definitions.schema.json` | all |

---

## 4. Requirement Traceability Matrix

| Milestone | Requirement IDs | Key AC focus | Contracts |
|---|---|---|---|
| H0 | AGT-002, AGT-007; BKD-001, BKD-006, BKD-009 | Service lifecycle, secure connectivity, connection health | `agent-ws-frame` |
| H1 | AGT-006; BKD-001, BKD-002, BKD-004 | Enrollment token lifecycle, server-issued identity, tenant binding | `agent-registration-*`, `agent-enrollment-credential` |
| H2 | AGT-003; BKD-003 | Initial snapshot, delta updates, idempotent reconciliation (AGT-003 AC7) | `device-profile` |
| H3 | AGT-010; BKD-007 | Integrity, atomic apply, ack, version idempotency | `agent-policy-update`, `agent-ack` |
| H4 | AGT-004; BKD-005, BKD-009 | Silver validity, envelope, stream routing, no silent drop | `silver-envelope`, `messaging-envelope`, DLQ |
| H5 | AGT-004, AGT-015; BKD-005 | ETW decode/recovery, continuity | `silver-envelope`, `agent-health-report` |
| H6 | AGT-004, AGT-015; BKD-005 | Bookmarks, gap reporting, Defender/PowerShell | `silver-envelope`, `agent-health-report` |
| H7 | AGT-008, AGT-009, AGT-013; BKD-009 | Priority lanes, offline spool, ack-before-delete, recorded drops | `agent-ack`, `silver-envelope` |
| H8 | AGT-005, AGT-012, AGT-014, AGT-015; BKD-006, BKD-010 | Health/continuity, adaptive throttling, protection | `agent-health-report`, `agent-resource-metrics` |

Definition of Done (every milestone): consumes the listed contracts (no re-derived
schemas); builds + clippy/lint + type-check clean; structured JSON logs with
`tenant_id`/`trace_id`/`event_id` and no secrets; unit + integration tests pass;
no mutation of upstream immutable payloads.

---

## 5. Test Strategy

- **Contract validation:** every emitted frame/envelope/silver event validated
  against its schema in CI; invalid fixtures must be rejected.
- **Unit:** frame codec, priority scheduler, buffer eviction with drop accounting,
  policy integrity/atomic apply, profile coalescing, collector decoders.
- **Integration:** H1 auth matrix (valid/invalid/expired/consumed/cross-tenant);
  reconnect + offline spool flush; duplicate batch replay idempotency; restart
  continuity via bookmarks; quarantine/DLQ on invalid Silver; health/continuity persistence.
- **Failure:** abrupt disconnect, broker unavailable, corrupted buffer entry,
  stale ETW session, policy integrity mismatch, tamper detection.
- **Resource:** verify CPU/RAM/disk caps and adaptive deferral under simulated pressure.

---

## 6. Dependencies & Prerequisites

- PostgreSQL with `db/migrations/0001_init.sql` applied (`mdr.agents`,
  `mdr.devices`, `mdr.agent_enrollment_credentials`, `mdr.agent_health_reports`).
- Redis (session registry, hot profile cache) and broker/EventBus with streams
  `mdr.silver.ingest` and `mdr.dlq` (ADR-0007).
- IAM/enrollment provisioning: out-of-band token issuance, RBAC, revocation.
- TLS certificates + trust bootstrap for self-signed MVP (ADR-0026).
- Downstream Silver consumer (Silver→Gold ingestion) available or stubbed.
- Build toolchain: Rust (agent), Python/FastAPI (gateway), schema validator in CI.

---

## 7. Deferred (Phase 2+ — do NOT implement in MVP)

- Remote command execution (AGT-011) beyond feature-gated seams.
- Multi-OS collectors (Linux/macOS) via the same Silver contract.
- Kafka/Event Hubs broker migration (ADR-0007 thresholds).
- Certificate CA-issued PKI replacing self-signed MVP (ADR-0026).
- Advanced adaptive ML thresholding beyond configured policy bounds.
