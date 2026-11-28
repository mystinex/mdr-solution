# Windows Endpoint Agent Architecture

Version: 1.1
Status: APPROVED - ALL PHASES
Gate 2 Approval: 2026-11-18
Scope: Phase 1 Windows desktop MVP, with Phase 2+ multi-OS extensibility seams.
Gate 1 Reference: Requirements approved `APPROVED - ALL PHASES` on 2026-11-18.

## 1. Purpose

This document defines the architecture for the Windows endpoint agent in the MDR
platform MVP. It covers the agent's responsibilities, component boundaries, data
flows, device-profile lifecycle, local buffering, secure transport, policy
distribution, remote-command seams, service lifecycle and failure behavior.

The design keeps the Bronze -> Silver -> Gold boundary intact:

- **Bronze** is the unmodified OS telemetry captured at the endpoint.
- **Silver** is the agent-enriched JSON transport payload.
- **Gold** is produced only at the backend ingestion boundary.

### 1.1 Implementation Posture

The Phase 1 Windows desktop agent is implemented in Rust as a single
multithreaded process (Tokio multi-threaded runtime). It integrates with the
Windows Service Control Manager for lifecycle, uses safe wrappers around
Windows telemetry APIs, and sits behind trait boundaries so Linux and macOS
collectors can be added without changing the Silver transport contract.

**Tenancy:** the agent is single-tenant per endpoint. Each installation is bound
to exactly one tenant at registration and must never transmit or accept data for
another tenant.

## 2. Architectural Drivers

- Requirements: `AGT-001` to `AGT-016`, `BKD-001` to `BKD-011`, `NRM-001` to
  `NRM-011`, `IAM-001` to `IAM-009`.
- Phase 1 scope: Windows 10 and Windows 11 desktop endpoints, 100 concurrent
  endpoints, command-line lifecycle management, policy distribution and
  telemetry collection including DNS and network activity.
- Security: tenant isolation, protected credentials, least privilege,
  outbound-initiated TLS transport and no plaintext secrets in logs.
- Resilience: bounded local buffering, retry with backoff, idempotent delivery,
  fail-passive behavior and graceful shutdown.
- Extensibility: OS-specific collectors and mappings must be replaceable for
  Linux, macOS and server onboarding without rewriting the Silver transport or
  backend normalization boundary.

## 3. System Context

```mermaid
flowchart LR
  OS["Windows OS sources<br/>Event Log, ETW, Defender,<br/>PowerShell, device/network/USB"] -->|Bronze| AG["Windows Endpoint Agent<br/>Rust, single process"]
  AG -->|"Silver JSON over WSS"| BE["Backend ingestion boundary"]
  BE -->|"Gold OCSF + envelope"| PIPE["Detection / Correlation /<br/>RAG / Scoring / Incident"]
  BE -->|"ack, policy, commands"| AG
  ADMIN["Admin / Enrollment"] -->|"token, CLI lifecycle"| AG
```

The agent is an outbound-only client. It does not accept inbound management
connections. All control operations flow over authenticated agent-initiated
connections.

## 4. Agent Components

| Component | Responsibility |
| :--- | :--- |
| Service Host and Lifecycle Manager | Runs as a Windows service, integrates with the Service Control Manager, supports graceful shutdown, start/stop/status and admin-only CLI lifecycle operations. |
| Collector Manager | Spawns and supervises OS-specific collectors as async tasks under one process; tracks source health; isolates failures. |
| Collector Adapters | OS-specific adapters for Windows Event Log, ETW, Microsoft Defender, PowerShell and device/network telemetry. Adapters emit Bronze records and source metadata. |
| Bronze Decoder | Preserves the original source payload and extracts only the fields needed for Silver enrichment and routing. It does not normalize to OCSF. |
| Device Profile Manager | Collects, refreshes and versions the endpoint device profile; detects changes; supplies registration and profile-update payloads. |
| Silver Enricher and Serializer | Attaches tenant, agent, device, event time, source provenance, priority, schema version, trace and idempotency metadata; serializes Silver JSON. |
| Priority Buffer | SQLite-backed bounded queue with P0/P1/P2 lanes, in-memory wakeup signals, event-driven scheduler, disk persistence, encryption at rest, retention limits and backpressure. |
| Transport Client | Outbound WSS connection, agent authentication, batching, acknowledgement handling, idempotent retry with exponential backoff and DLQ routing. |
| Policy Manager | Receives authenticated policy updates, validates version and content, applies atomically, reports the applied version and supports rollback on failure. |
| Command Dispatcher | Validates allowlisted backend commands and enforces idempotency. Designed for remote command execution; implementation is deferred and feature-gated. |
| Resource Governor | Observes CPU, memory, disk, battery and network conditions; throttles or defers non-critical collection and bulk transmission using backend-supplied thresholds. |
| Resource Metrics Collector | Collects CPU, memory and disk utilization at a policy-configured interval (with a default when unset) and transmits resource metrics to the backend; metric failures are isolated from security event collection. |
| Credential Store | Custom encrypted store for enrollment results, agent credentials and secrets; supports renewal and revocation. |
| Health and Diagnostics | Reports agent operational health, heartbeat, buffer state, source availability, last-processed position, collection gaps, last successful transmission and policy version. |

### 4.1 Concurrency Model

- The agent is a **single process** using a multi-threaded Tokio runtime.
- Each collector runs as an independent async task supervised by the Collector
  Manager; a failing collector is restarted or marked unhealthy without
  terminating the service.
- Buffer, transport, policy and command paths run as separate tasks coordinated
  through channels and per-priority wakeup signals.
- CPU-bound decoding work is moved to a bounded blocking pool to avoid starving
  async I/O.
- The Resource Metrics Collector and Resource Governor run as their own tasks;
  metric or throttling failures degrade operational telemetry only and never
  interrupt security event collection.

## 5. Device Profile Lifecycle

The device profile is an MVP P0 capability (`AGT-003`, `BKD-003`). The agent owns
collection and change detection; the backend owns durable profile storage,
tenant/agent binding and reconciliation.

### 5.1 Profile Identity

- The agent generates a stable local instance GUID at install time and reads the
  OS machine GUID, persisting both in the protected local store.
- The agent sends these identifiers at registration; the **backend generates the
  tenant-scoped `device_id` and `agent_id` UUIDs** derived from the agent GUID.
  Backend-side generation keeps identity authoritative and idempotent.
- `device_id` survives service restarts, upgrades and normal reconnections.
- Reinstallation or credential renewal triggers re-registration and backend
  identity reconciliation rather than silent creation of a duplicate device.
- The backend profile key is the tenant-scoped device identity, with `agent_id`
  and `device_id` retained for traceability.

### 5.2 Initial Collection

At service startup, before or during registration, the Device Profile Manager
collects:

- Hostname.
- Operating system name, version, build and architecture.
- Processor, memory and storage details where available.
- Network interfaces and current IP/MAC addresses.
- Agent version and installed configuration version.
- The stable local instance GUID and OS machine GUID.

Missing or unavailable attributes do not block registration. The profile
payload identifies which attributes are unavailable rather than inventing
values.

### 5.3 Registration-Time Transmission

- The initial profile snapshot is included in the agent registration request.
- The backend creates the device profile on successful registration and binds it
  to the tenant, Agent ID and device ID.
- If registration is retried, the operation is idempotent and must not create a
  duplicate profile for the same device.
- The agent records the profile version and observation time used at
  registration.
- Profile delivery is agent-push only in the MVP. The backend does not initiate
  inbound connections to fetch a profile from the endpoint.

### 5.4 Runtime Refresh and Change Detection

- The agent refreshes the profile on a configurable schedule. The default MVP
  interval is 5 minutes and may be changed through agent policy.
- The agent also refreshes on relevant triggers: network address change,
  hostname change, OS update or resume from sleep/hibernation.
- The agent compares the current profile with the last reported snapshot.
- When a material attribute changes, the agent creates a new monotonic
  `profile_version`, records `observed_at`, and sends a profile update.
- A full snapshot is sent for each accepted change to simplify reconciliation;
  unchanged fields remain visible to the backend.
- The agent coalesces consecutive offline changes and transmits only the latest
  profile snapshot on reconnect. Profile updates must not grow the telemetry
  buffer without bound.

### 5.5 Backend Update and Reconciliation

- The backend upserts the existing profile for the tenant and device.
- Omitted or unavailable attributes do not erase previously known values unless
  the agent explicitly reports removal.
- The backend updates last-seen and last-updated timestamps.
- Normal reconnection or service restart must not create duplicate profiles.
- Re-registration after reinstall or credential renewal is reconciled by device
  identity, Agent ID and tenant scope.

### 5.6 Failure and Degraded Behavior

- If an OS query fails, the agent reports the available attributes and marks the
  missing ones; registration and event collection continue.
- If the profile update cannot be delivered, the latest snapshot is retained and
  retried after reconnection. Older snapshots are superseded by newer ones.
- If the backend cannot apply a profile update, it returns a retryable error and
  the agent retries with the same `profile_version` and idempotency key.
- Profile refresh failures are observable but do not interrupt security event
  collection.

### 5.7 Security and Observability

- Profile data is tenant-scoped and never shared across tenants.
- Profile payloads do not include secrets, enrollment tokens or credentials.
- Profile changes and re-registration reconciliation are recorded as security
  relevant events in the audit trail.
- Metrics include refresh count, refresh failures, update transmissions,
  accepted profile version and last successful profile update time.

## 6. Telemetry and Silver Pipeline

```mermaid
sequenceDiagram
  participant OS as Windows sources
  participant C as Collector
  participant D as Bronze Decoder
  participant E as Silver Enricher
  participant B as Priority Buffer (SQLite)
  participant T as Transport (WSS)
  participant BE as Backend
  OS->>C: Bronze record
  C->>D: raw payload + source metadata
  D->>E: routing fields + raw reference
  E->>B: Silver JSON (priority tagged)
  B->>T: per-priority wakeup signal
  T->>BE: batched Silver frames
  BE-->>T: ack (accepted/rejected/retryable)
  T->>B: evict acked / retry unacked
```

1. Collector adapters capture Bronze records and source metadata.
2. The Bronze decoder preserves the raw payload and extracts routing fields.
3. The Device Profile Manager supplies agent/device context.
4. The Silver Enricher attaches `tenant_id`, `agent_id`, `device_id`,
   `event_time`, source provenance, priority, schema version, trace identifier
   and idempotency key.
5. The serializer produces canonical Silver JSON.
6. The Priority Buffer accepts the Silver payload under the current resource and
   connectivity policy.
7. The Transport Client batches, authenticates, transmits and waits for
   acknowledgement.
8. Only an acknowledged Silver payload is eligible for buffer eviction; retries
   preserve the same idempotency key.

## 7. Buffering and Priority Lanes

The buffer uses a **hybrid design**:

- **Storage:** a single SQLite database (`events` table with a `priority`
  column and partial indexes) in WAL mode. Splitting into per-priority tables is
  a supported future optimization if contention requires it.
- **Wakeup signals:** separate in-memory `Notify` handles per priority (P0, P1,
  P2) so a P0 arrival immediately wakes the P0 sender without scanning other
  lanes.
- **Scheduler:** an event-driven `sleep_until` scheduler computes the next P1/P2
  deadline and sleeps until it; P0 bypasses waiting. There is no busy polling.
- **Persistence:** the SQLite database is encrypted at rest using AES-256-GCM
  for sensitive payload columns/blobs, with the data key protected by Windows
  DPAPI/CNG; the database file is ACL-protected against non-privileged access.
- **At-rest encryption scope:** buffered telemetry, agent configuration and
  other sensitive local state are encrypted at rest; agent credentials are
  covered by the credential store (§9).
- **Bounds:** buffers are bounded by count and bytes, with separate priority
  classes. P0 events are never starved by P1 or P2 traffic.
- **Latency targets:** P0 is transmitted immediately without waiting for P1/P2.
  P1 targets delivery within 60 seconds and P2 within 10 minutes at the 99th
  percentile; both are configurable within approved bounds (`AGT-008`).
- **Batching and maximum reporting delay:** P1/P2 transmission supports
  configurable batching and a configurable maximum reporting delay within
  approved bounds (`AGT-008`, `ADR-0026`). The configured P1/P2 maximum reporting
  delay defaults to no greater than the shortest active correlation window;
  correlation-critical events bypass it.
- **Correlation-critical bypass:** events identified as correlation-critical by
  the applied policy bypass batching and are transmitted immediately, so
  short-window correlation at the backend is not starved by P1/P2 delays
  (`AGT-008`, `ADR-0030`).
- **Retention:** capacity defaults to 500 MB or 72 hours, whichever is reached
  first, configurable between 100 MB and 2 GB. Eviction follows the configured
  policy; silent discard is not permitted and dropped events are recorded.
- **Idempotency:** retries preserve the same idempotency key; only acknowledged
  payloads are evicted, preventing unnecessary duplicate transmission.
- **Reconnection:** reconnecting preserves buffered Silver payloads and pending
  profile updates.

## 8. Transport (WebSocket over TLS)

- The agent initiates an outbound `wss://` WebSocket connection over TLS,
  enforces TLS 1.2+ (preferring TLS 1.3), validates the backend certificate
  against trusted CAs and supports optional SPKI/CA pinning.
- For the MVP, the backend may present a deployment-provided self-signed
  certificate; the agent trusts it through configured CA trust or SPKI pinning
  and never disables certificate validation (`AGT-007`, `ADR-0026`).
- Authentication uses the agent ID and agent-specific credentials during the
  connection handshake; unauthenticated or unauthorized backend messages are
  rejected.
- Bidirectional frame types: `telemetry_batch`, `ack`, `policy_update`,
  `command`, `command_result`, `heartbeat` and `health_report`.
- Telemetry is batched; the backend acknowledges per batch with accepted,
  rejected and retryable item lists.
- Retry uses exponential backoff with jitter and respects backend
  `Retry-After`-style hints; reconnection timing is configurable and avoids
  overwhelming the backend.
- Permanent failures and exhausted retries route to the configured local DLQ
  path and raise a health signal. Backend-side processing failures (validation,
  normalization, detection) are handled by the backend DLQ separately.
- Health signals (heartbeat) let both sides detect connection loss and trigger
  reconnection.

## 9. Registration, Identity and Credentials

- First startup uses the tenant enrollment token to register over the secure
  connection; unsupported or consumed tokens are rejected by the backend.
- The backend returns the server-generated Agent ID and device ID, agent-specific
  credentials and the current policy version.
- Credentials are stored in a **custom encrypted store** (AES-256-GCM; data key
  protected by Windows DPAPI/CNG). Credentials and enrollment tokens never
  appear in plaintext logs or configuration.
- The agent stops using revoked credentials and supports backend-authorized
  renewal and re-registration. During rotation, new credentials are adopted with
  an overlap window so in-flight transmissions are not lost.
- Registration failures retry according to a configurable retry policy.

## 10. Policy Distribution

- Policy updates arrive over the authenticated agent-initiated WebSocket
  connection.
- The agent validates the policy version, integrity and schema support before
  applying it.
- Valid updates apply atomically without manual endpoint intervention.
- Invalid or incompatible policy is rejected; the previous working policy
  remains active and the rejection reason is reported.
- The agent reports the applied policy version and maintains it for
  troubleshooting and audit.
- Policy changes do not interrupt critical agent operations or cause service
  instability.
- Policy updates are the only backend-initiated agent operational action in the
  MVP; command execution remains deferred (see §11, `ADR-0028`).

## 11. Remote Command Execution (Designed, Deferred)

Remote command execution is designed now but is **not implemented in the MVP**
(feature-gated off; `AGT-011` is a future release).

- The backend may dispatch commands only over the authenticated connection.
- The Command Dispatcher validates each command against an allowlist (for
  example health check, status, diagnostics and policy refresh) and enforces
  unique command IDs with idempotency controls.
- Unsupported or unauthorized commands are rejected and the rejection is
  reported.
- Execution status and results are returned as `command_result` frames and
  recorded locally with command ID, timestamp and outcome.
- Autonomous remediation and unrestricted endpoint command execution are
  explicitly unsupported.

## 12. Resource Governance and Adaptive Thresholds

- The backend policy supplies CPU, memory, disk, battery and network thresholds
  and adaptive-behavior settings.
- The agent monitors endpoint and network health and evaluates it against those
  thresholds.
- When resources or connectivity are constrained, the agent reduces or defers
  **non-critical** collection and bulk transmission; critical P0 events are
  unaffected.
- Normal behavior resumes when conditions recover.
- Significant adaptive behavior changes and their reasons are reported to the
  backend.
- Adaptive behavior must never silently discard buffered security events.

## 13. Clock Drift

- The agent records the original `event_time` (OS-provided UTC) and the
  `collection_time`, preserving source timezone/offset where available.
- The **backend detects and flags clock drift** by comparing event, collection
  and ingest timestamps; the agent does not correct or rewrite event time.
- Timestamp normalization and original-value preservation are governed by the
  backend normalization requirements (`NRM-006`).

## 14. Observability

The agent supports both push and local channels:

- **Push to backend:** operational metrics and logs are pushed over the
  authenticated connection when requested by an authorized backend command
  (for example diagnostics) and via periodic health reports.
- **Local logging:** file-based logs with a configurable level and destination
  for development and field debugging, enabled through configuration/policy.
- Operational telemetry is kept distinct from durable security/audit records.
- No secrets, credentials, enrollment tokens or encryption keys appear in logs.

## 15. Failure, Retry, Timeout and DLQ Handling

- Retry uses exponential backoff with jitter; retryable errors are distinguished
  from permanent errors.
- Exhausted or permanently failed items move to the local DLQ and raise health
  signals; unacknowledged payloads remain in the buffer.
- Per-request timeouts prevent stalled operations from blocking the pipeline.
- A failed source, collector, buffer operation or transport attempt must not
  crash the service or block unrelated collection.
- Fail-passive mode preserves buffered data and reports diagnostics rather than
  degrading the endpoint.
- Graceful shutdown flushes buffer state and closes the connection cleanly.

### 15.1 Collection Continuity

- Each collector persists its last-processed position (for example Event Log
  record ID or ETW timestamp bookmark) in the protected local store.
- After a stop, crash, upgrade or policy change, collection resumes from the
  persisted position; events the OS still retains are re-read rather than
  silently lost (`AGT-015`).
- Gaps that cannot be recovered are recorded with their time range and reason
  and reported to the backend.
- Authorized operators can query collection state and last-processed positions
  through diagnostics/CLI.

### 15.2 Service and Installation Protection

- The service runs under a least-privilege service identity with SCM permissions
  that prevent non-administrators from stopping or modifying it.
- Installation directory ACLs are restricted to `SYSTEM`, `Administrators` and
  the service SID; non-administrators cannot modify or delete protected files.
- Service configuration changes require administrator privileges, while
  authorized administrators retain stop, repair and uninstall ability.
- Unexpected termination and detected tampering are reported to the backend when
  connectivity is available (`AGT-012`).
- Protection mechanisms must not interfere with legitimate Windows
  administration, OS updates or authorized agent maintenance.

## 16. Architectural Qualities

### 16.1 Extensibility

- Collectors implement a common `Collector` trait; Linux and macOS collectors
  are added as new implementations without changing Silver serialization or the
  backend boundary.
- Transport and storage sit behind adapter traits so WSS/SQLite can be replaced
  without domain rewrites.
- Silver and policy schemas are versioned and negotiated.
- Device profile attributes are extensible; OS-specific fields are optional and
  do not require schema-breaking changes.
- Server and cloud onboarding can reuse the same registration, profile, buffer
  and transport contracts.

### 16.2 High Availability and Resilience

- Outbound-only connectivity tolerates NAT and roaming networks.
- Durable, bounded buffering survives restarts, crashes and outages.
- Idempotent retries and post-persistence acknowledgements prevent duplicates.
- Circuit-breaker style behavior suspends failing transports and backs off
  instead of hammering the backend.
- Single-process task isolation prevents one failing collector from taking down
  the service.

### 16.3 Resource Sustainability

- Strict CPU, memory and disk budgets on the endpoint, enforced by the Resource
  Governor and backend policy thresholds.
- Batch transmission and compression reduce network cost.
- Bounded buffer with retention/TTL policies prevents unbounded disk growth.
- Blocking decode work is isolated to a bounded pool to protect async I/O.

## 17. Component Technical Stack Matrix

| Layer | Phase 1 MVP | Phase 2+ target |
| :--- | :--- | :--- |
| Language/runtime | Rust (stable), Tokio multi-threaded | Same |
| Windows APIs | `windows-rs` (Event Log, ETW, SCM, DPAPI/CNG) | Linux/macOS equivalents behind trait |
| Serialization | `serde` + `serde_json` | Same, versioned schemas |
| Buffer store | SQLite (`rusqlite`/`sqlx`) WAL + AES-256-GCM | Pluggable repository trait |
| Transport | `tokio-tungstenite` + `rustls` (WSS) | Adapter trait (alt gateway/broker) |
| Cryptography | `aes-gcm`; Windows DPAPI/CNG key protection | OS keystore abstraction |
| CLI | `clap` | Same |
| Logging/tracing | `tracing` + `tracing-subscriber` (file) | Same + remote push |
| Config | TOML/JSON + backend policy | Same |
| Error handling | `thiserror`/`anyhow` | Same |

## 18. Phase 1 MVP Implementation Sequence

1. Service host, Windows service integration and admin-only CLI lifecycle.
2. Protected identity/credential store, enrollment token handling and
   registration flow.
3. Device Profile Manager, initial snapshot and registration-time profile send.
4. Windows Event Log and ETW collector adapters with source health tracking.
5. Bronze decoder and Microsoft Defender/PowerShell source adapters.
6. Silver enrichment, schema versioning and serializer.
7. SQLite priority buffer with per-priority wakeups, encryption and retention
   controls.
8. WebSocket (WSS) transport with authentication, batching, retry, idempotency
   and acknowledgement.
9. Device-profile refresh, change detection, profile update transmission and
   offline coalescing.
10. Policy distribution and atomic application.
11. Resource governor, adaptive thresholds, fail-passive behavior and graceful
    shutdown.
12. Remote-command dispatcher seams (feature-gated, no execution in MVP).
13. Health reporting, diagnostics and hardening tests.
14. Resource metrics collection and transmission at the policy-configured
    interval.
15. Collection continuity (last-processed position and gap reporting) and
    service/installation protection hardening.

## 19. Phase 2+ Extensibility Seams

- Collector adapters are OS-specific implementations behind a common collector
  contract; Linux and macOS collectors can be added without changing the Silver
  serializer or backend boundary.
- Silver and policy schemas are versioned and negotiated.
- Transport and authentication remain adapter boundaries so the agent can move
  to alternative broker or gateway models without domain rewrites.
- Device profile attributes are extensible; OS-specific fields are optional and
  do not require schema-breaking changes.
- Server and cloud onboarding can reuse the same registration, profile, buffer
  and transport contracts.

## 20. Required Phase 1 Contract Schemas

The following schemas must be defined by `@mdr-contract` before implementation:

- Agent registration request: enrollment token, agent version, OS context,
  local instance GUID, OS machine GUID and initial device profile snapshot.
- Agent registration response: server-generated Agent ID and device ID, agent
  credentials, tenant binding and current policy version.
- Device profile snapshot and update: stable identity references, profile
  version, observed time, hostname, OS details, hardware details, network
  interfaces and availability markers.
- Silver event envelope: raw payload reference, tenant, agent, device, event
  time, collection time, source provenance, priority, schema version, trace and
  idempotency.
- WebSocket frame definitions: `telemetry_batch`, `ack`, `policy_update`,
  `command`, `command_result`, `heartbeat`, `health_report`.
- Policy update envelope: policy version, integrity metadata, scope and content.
- Agent health report: heartbeat, source health, buffer state, last-processed
  position, collection gaps, policy version and last successful transmission.
- Resource metrics report: CPU, memory and disk utilization samples with
  collection interval, observed time and availability markers.
- Acknowledgement and retry envelope: accepted or rejected items, retryable
  errors and DLQ routing.
- DLQ envelope: failed payload reference, failure class, attempt count and
  trace context.
- Command envelope (deferred implementation): command ID, allowlisted command
  type, parameters, idempotency key and result schema.
- Trace and idempotency field definitions used across the above.

## 21. Related Decisions

- `ADR-0001`: Device profile collection and refresh lifecycle.
- `ADR-0002`: WebSocket (WSS) agent transport.
- `ADR-0003`: SQLite buffering with hybrid priority scheduling.
- `ADR-0004`: Custom encrypted credential store and rotation.
- `ADR-0005`: Single-process multithreaded collector model.

## 22. Gate 2 Status

This architecture is `APPROVED - ALL PHASES` with Gate 2 Approval recorded on 2026-11-18. Gate 2 is locked; `/contract` (Gate 3) is now unlocked.
