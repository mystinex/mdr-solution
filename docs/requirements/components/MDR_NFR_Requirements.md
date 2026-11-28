# MDR - Non-Functional Requirements

Section 5 of the MDR Requirements Document.

**Format of each requirement:** ID and name, Requirement, Acceptance Criteria, Priority, Release, Status.

**Priority key:**
- P0: must work for the MVP to be accepted
- P1: required for the MVP release; may be deferred only through an approved, recorded scope exception
- P2: desirable; may be reduced without affecting MVP acceptance

Unless a requirement states otherwise, requirements are Release: MVP and Status: APPROVED - ALL PHASES.

**Scope note:** This document defines *what* the platform must achieve and the criteria by
which acceptance is verified. Implementation choices — transport protocol, message broker,
storage engine, deployment topology, cryptographic library, retry algorithm, partitioning
key and process decomposition — are design decisions and are intentionally not specified
here. See §5.10.

---

## 5.1 Performance Requirements

### PRF-001: Agent Memory Usage

**Requirement:**
The agent shall use no more than 15 MB of memory when idle and no more than 75 MB under
heavy event load, measured on the reference endpoint profile and reference workload
defined by design.

**Acceptance Criteria:**
1. The agent's resident memory (RSS) shall not exceed 15 MB when idle.
2. The agent's resident memory (RSS) shall not exceed 75 MB under the peak telemetry load defined by the reference workload.
3. When the configured memory bound is approached, the agent shall apply its defined backpressure and retention policy without terminating and without silently discarding security events; any dropped events shall be recorded.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

### PRF-002: Agent CPU Usage

**Requirement:**
The agent shall use less than 1% CPU on average over a defined measurement window on the
reference endpoint profile, during both steady-state operation and backlog transmission.

**Acceptance Criteria:**
1. Average agent CPU use shall stay under 1% sustained during standard workspace operation.
2. The CPU bound shall also hold while the agent is transmitting buffered events after a network outage.
3. The measurement window, sampling method and reference workload shall be documented and repeatable.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

### PRF-003: Critical Event Latency

**Requirement:**
The agent shall transmit P0 (critical) events without waiting for P1 or P2 delivery and shall
meet the following 99th-percentile latency targets under the reference workload, excluding
periods of network unavailability:
- ETW-sourced P0 events: within 250 ms of the agent receiving the event.
- Windows Event Log-sourced P0 events: within 5 seconds of the source record creation timestamp.

**Acceptance Criteria:**
1. P0 events shall not be delayed by P1 or P2 delivery, bulk transfer or backlog.
2. ETW-sourced P0 transmission latency shall meet the 250 ms p99 target.
3. Windows Event Log-sourced P0 total latency shall meet the 5-second p99 target, measured from source record creation to transmission from the endpoint.
4. P0 classification shall be driven by the detection content catalog; the agent shall not hardcode event-specific priority decisions.
5. If the network is down, the agent shall store events locally and send them in priority order once the connection returns.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

### PRF-004: Network Bandwidth

**Requirement:**
The agent shall use no more than 5 KB/s of network bandwidth on average per endpoint over a
defined measurement window during steady-state operation, with a bounded catch-up allowance
while draining a backlog.

**Acceptance Criteria:**
1. Average outbound traffic shall not exceed 5 KB/s per endpoint during standard workstation operation.
2. During backlog drain, outbound traffic shall not exceed 25 KB/s per endpoint and the backlog shall drain within the defined catch-up window.
3. Lower-priority events shall be grouped so that the steady-state bound is met without delaying P0 events.
4. Short bursts required to meet P0 obligations shall be permitted within a defined burst allowance.
5. The P0 latency target (PRF-003) shall take precedence over both bandwidth bounds.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

### PRF-005: Power and Battery Impact

**Requirement:**
The agent shall not reduce battery runtime by more than 1% on the reference laptop profile over
a defined measurement workload.

**Acceptance Criteria:**
1. Measured battery runtime reduction attributable to the agent shall not exceed 1% over the defined workload.
2. The measurement workload, reference device and measurement method shall be documented and repeatable.
3. The agent shall not be classified as high energy impact by the documented measurement method.

**Priority: P1**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

### PRF-006: Battery-Saver Behavior

**Requirement:**
The agent shall reduce non-critical collection and transmission activity when the device is in battery-saver mode, without delaying P0 events.

**Acceptance Criteria:**
1. The agent shall detect when the device enters a low-power or battery-saver mode.
2. The agent shall automatically reduce non-critical collection frequency while in battery-saver mode.
3. The agent shall automatically reduce the frequency of non-critical event transmission while in battery-saver mode.
4. Critical events shall not be slowed down by this change.
5. The agent shall restore normal collection and transmission behavior when the device exits battery-saver mode.
6. The agent shall record when battery-saver behavior is active.

**Priority: P1**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

## 5.2 Scalability Requirements

Scalability is split into an MVP scope (first phase) and a Production scope (future release). Completing the MVP scope achieves the MVP. The Production scope is then built on top of it.

### 5.2.1 MVP Scope

### SCL-001: Endpoint Scale (MVP)

**Requirement:**
The MVP shall support 100 endpoints.

**Acceptance Criteria:**
1. The MVP shall support around 100 endpoints connected to the backend and sending telemetry.
2. The MVP scale shall be large enough to test the architecture.
3. Scale validation shall simulate the target endpoint count and telemetry rate.
4. The MVP shall sustain at least 250 events/second at peak and 10 million events/day at the reference workload.
5. Scaling beyond 100 endpoints shall be covered by the Production requirements (SCL-004).

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

### SCL-002: Single-Host Deployment (MVP)

**Requirement:**
For the MVP, all backend services shall be deployable and operable on a single host, with
each service independently deployable and upgradable.

**Acceptance Criteria:**
1. All backend services shall be deployable on a single host for the MVP.
2. Each service shall be independently deployable and versioned.
3. Starting, stopping or upgrading one service shall not interrupt telemetry ingestion beyond the availability target.
4. The deployment shall be reproducible from versioned artifacts.
5. The specific service decomposition and packaging shall be defined in design.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

### SCL-003: Event Affinity and Correlation Correctness (MVP)

**Requirement:**
Events from the same tenant and device shall be processed in a way that preserves correlation
correctness across retries, restarts and out-of-order delivery.

**Acceptance Criteria:**
1. Correlation shall remain correct for events from the same tenant and device, including after retries, reconnections and out-of-order delivery.
2. Correlation state shall survive process or service restarts without losing active sequences, thresholds or time windows.
3. A retried or replayed event shall not change a correlation outcome that was already determined by the same input.
4. The processing approach shall not require global ordering across tenants or devices.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

### 5.2.2 Production Scope (Future Release)

### SCL-004: Endpoint Scale (Production)

**Requirement:**
The production release shall scale to 1000+ endpoints and then to 10000+ endpoints.

**Acceptance Criteria:**
1. The product shall scale to 1000+ endpoints.
2. The product shall then scale to 10000+ endpoints.
3. Scale validation shall simulate the target endpoint counts and telemetry rates.
4. The MVP code and components shall be reusable and shall scale to support production deployment.

**Priority: P1**
**Release: Production**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

### SCL-005: Horizontal Scaling of Components (Production)

**Requirement:**
In production, backend services shall scale horizontally and independently to meet the
production scale and latency targets.

**Acceptance Criteria:**
1. Each independently deployable service shall be able to scale out horizontally.
2. Scaling one service shall not require scaling or redeploying unrelated services.
3. Correlation correctness shall be preserved when services scale out or rebalance.
4. A service-instance failure shall not produce duplicate detections or incidents.
5. Correlation processing shall be able to scale independently of event normalization and detection.
6. In public cloud, horizontal scaling shall be automated within the deployment region.

**Priority: P1**
**Release: Production**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

### SCL-006: Production Portability and Deployment Options

**Requirement:**
Production shall support higher event volume and retention without being bound to a single
messaging, storage or cloud vendor.

**Acceptance Criteria:**
1. The mechanism used to deliver events between services shall be replaceable without changes to pipeline logic or contracts.
2. Cold storage shall be replaceable without changes to pipeline logic or contracts.
3. Operational state shall remain durable and recoverable within the defined RPO and RTO.
4. Replacing a vendor service shall not require redesigning detection, correlation or incident logic.
5. Portability shall be validated by a documented migration test before production deployment.

**Priority: P1**
**Release: Production**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

## 5.3 Reliability Requirements

### REL-001: No System Crash or Boot Freeze

**Requirement:**
The agent shall never cause a Windows crash (blue screen) or boot freeze.

**Acceptance Criteria:**
1. The agent shall never cause a Windows Blue Screen of Death (BSOD).
2. The agent shall never cause a system boot freeze.
3. The MVP agent shall run as a user-space Windows service.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

### REL-002: Crash Recovery and Fail-Passive Mode

**Requirement:**
The agent shall recover automatically from an unexpected termination according to a configured
recovery policy, and shall enter Fail-Passive Mode after repeated failures within a configured
window instead of degrading endpoint performance.

**Acceptance Criteria:**
1. After an unexpected termination, the agent shall restart automatically according to the configured recovery policy without operator intervention.
2. The default recovery policy shall attempt up to 3 restarts within 10 minutes.
3. If the agent fails repeatedly within the configured window, it shall enter Fail-Passive Mode.
4. In Fail-Passive Mode, the agent shall pause its telemetry loops.
5. In Fail-Passive Mode, the agent shall alert the backend of its diagnostics state.
6. Fail-Passive Mode shall not degrade the user machine's performance.
7. The agent shall leave Fail-Passive Mode after a defined stable period or upon authorized instruction.
8. Recovery policy values and bounds shall be configurable.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

### REL-003: Event Handling During Network Outage

**Requirement:**
Events generated during a network outage shall be stored durably and encrypted on the endpoint
and sent in priority order when the connection returns, within the bandwidth limit.

**Acceptance Criteria:**
1. When the network drops or the connection quality fails completely, the agent shall buffer events durably and encrypted at rest.
2. Buffered events shall survive agent restart without loss or corruption.
3. When the connection returns, the agent shall send the backlog in priority order.
4. Sending the backlog shall respect the catch-up bandwidth allowance (PRF-004) and the CPU safety thresholds.
5. When the configured local storage limit is reached, the defined retention policy shall be applied, the number of dropped events shall be recorded, and critical events shall be retained in preference to non-critical events where the policy permits.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

### REL-004: Durable and Repeat-Safe Processing

**Requirement:**
Event delivery between backend services shall survive process restarts, and processing shall be
idempotent, so a retry never creates duplicate detections or incidents.

**Acceptance Criteria:**
1. Inter-service event delivery shall be durable across process and service restarts.
2. Event processing shall be idempotent.
3. A retried or repeated message shall not create a duplicate detection or incident.
4. Incident and correlation state shall be saved so processing can continue after a failure.
5. After recovery, the system shall reconcile state so that no committed event is lost and no detection or incident is duplicated.
6. Every event payload shall carry the tenant, agent and device identifiers plus the event occurrence timestamp and ingestion timestamp.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

### REL-005: Persistent Correlation and Incident State

**Requirement:**
Correlation and incident state shall be durable and shall be recovered after a restart within the
defined recovery objective.

**Acceptance Criteria:**
1. Correlation and incident state shall survive process and service restarts.
2. Active sequences, thresholds and time-window progress shall be restored after restart.
3. Completed correlation results and the findings they emitted shall be retained according to the retention policy.
4. Enriched events and their processing history shall be retained according to the retention policy.
5. After a restart, processing shall resume without duplicate or missed correlation outcomes.
6. Correlation and incident state shall meet an RPO of 15 minutes and an RTO of 30 minutes for the MVP.

**Priority: P1**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

### REL-006: Dead-Letter Handling and Replay

**Requirement:**
Events that cannot be processed after the configured retry policy shall be isolated in a dead-letter store and shall be replayable by authorized operators.

**Acceptance Criteria:**
1. Unprocessable or repeatedly failing events shall be moved to a dead-letter store rather than discarded.
2. Each dead-letter record shall include the failure reason, timestamp, source stage and original event reference.
3. Dead-letter depth and growth shall be observable and alertable.
4. Authorized operators shall be able to replay dead-letter events.
5. Replay shall be idempotent and shall not create duplicate detections or incidents.
6. Replay actions shall be recorded in the audit trail.
7. The original event shall remain preserved after dead-lettering.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

### REL-007: Event Identity, Trace and Idempotency Propagation

**Requirement:**
Tenant, agent, device, event, trace and idempotency identifiers shall be propagated across every synchronous and asynchronous boundary.

**Acceptance Criteria:**
1. Every event shall carry a stable event identity and an idempotency key.
2. Tenant, agent and device identifiers shall be preserved across all processing stages.
3. A trace identifier shall allow an event to be followed from ingestion through normalization, detection, enrichment, scoring, incident creation and notification.
4. The idempotency key shall remain stable across retries, dead-lettering and replay.
5. Identifier propagation shall not expose secrets or unnecessary personal data in operational telemetry.
6. Missing or conflicting identifiers shall be rejected or quarantined and recorded.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

## 5.4 Security Requirements

### SEC-001: Secure Communication

**Requirement:**
All agent-to-backend traffic shall use TLS 1.3.

**Acceptance Criteria:**
1. The agent shall establish a secure, outbound-initiated connection to the backend using TLS 1.3.
2. If the network blocks the primary transport, an alternate secure transport using TLS 1.3 shall be used.
3. Connections shall be outbound from the agent, so they pass through enterprise firewalls.
4. Agent registration requests shall be accepted only over a secure connection.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

### SEC-002: Agent Authentication

**Requirement:**
Every agent shall be authenticated with its tenant token, device identity, Agent ID and secret.

**Acceptance Criteria:**
1. First registration shall be validated using the tenant enrollment token.
2. Registration shall bind the agent identity to the enrolled device so that the credential cannot be reused on a different device without an authorized re-enrollment.
3. The backend shall return a unique Agent ID and agent-specific secret key to the agent.
4. Later connections shall be authenticated using the device identity, Agent ID and secret key.
5. The agent shall store the secret key encrypted on the device.
6. Agent IDs shall be unique and shall not be derived from endpoint-provided identifiers, to avoid duplicate IDs from cloned machines.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

### SEC-003: Data Protection on the Endpoint

**Requirement:**
Data stored on the endpoint shall be encrypted at rest.

**Acceptance Criteria:**
1. All files stored locally by the agent shall be encrypted at rest.
2. This shall include offline buffered events, configuration rules and identity tokens.
3. Encryption shall use AES-256.
4. Encryption keys shall be protected by an operating-system or hardware-backed key store and shall not be stored alongside ciphertext in plaintext.
5. Data shall be encrypted before it is written to persistent storage.
6. The agent's local diagnostic log shall also be encrypted at rest.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

### SEC-004: Memory Self-Defense

**Requirement:**
The agent shall prevent recovery of secrets and cryptographic material from process memory or
diagnostic artifacts after use, including by local malware with administrative privileges.

**Acceptance Criteria:**
1. Cryptographic keys shall not remain recoverable from process memory after use.
2. Asymmetric certificates shall not remain recoverable from process memory after use.
3. Connection secrets shall not remain recoverable from process memory after use.
4. Sensitive values shall not be recoverable from memory dumps, crash dumps or other diagnostic artifacts.

**Priority: P1**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

### SEC-005: Tenant Isolation

**Requirement:**
One tenant shall never be able to see another tenant's data.

**Acceptance Criteria:**
1. The backend shall enforce tenant boundaries.
2. Agent-collected data shall be isolated by tenant.
3. Each device profile shall be stored by tenant and device or agent identity.
4. The correlation key shall include the tenant ID.
5. Tenant users shall be able to access only their own tenant's data through role-based access control (RBAC).
6. Unauthorized agents shall not be able to register or access tenant resources.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

### SEC-006: Safe Detection Rules

**Requirement:**
Detection content and patterns shall be validated so that untrusted or malformed content cannot
execute unsafe logic.

**Acceptance Criteria:**
1. Untrusted detection content shall not be able to execute arbitrary code or unsafe logic.
2. Untrusted regex patterns shall not be able to execute arbitrary code or unsafe logic.
3. Template and pattern fields shall be validated against their defined schema.
4. Field paths shall be validated against the pinned OCSF version and the MDR event model.
5. Only supported and documented operators shall be accepted.
6. If a template has invalid fields, the engine shall log a validation error and ignore that template.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

### SEC-007: Protected Updates

**Requirement:**
Updates to agent policy, agent software and detection rules shall be protected against unauthorized change.

**Acceptance Criteria:**
1. Configuration updates shall be protected against unauthorized change.
2. Authorized administrators shall be able to initiate agent software upgrades for registered agents.
3. The agent software shall be code signed.
4. Detection content shall be versioned.
5. Detection content shall record its ownership and lifecycle status (draft, testing, production or deprecated).
6. Unauthorized or corrupted updates shall be rejected.

**Priority: P1**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

### SEC-008: Credential Handling

**Requirement:**
Passwords and API keys shall never be stored in plain text.

**Acceptance Criteria:**
1. User passwords shall be stored using a memory-hard password-hashing algorithm.
2. User passwords shall never be stored in plain text or with reversible encryption.
3. Application credentials shall be stored in an approved secrets store and never in source-controlled configuration.
4. Passwords, API keys, tokens and private keys shall not be hardcoded in source code, prompts, tests, logs or configuration committed to Git.
5. The agent's secret key shall be stored encrypted on the endpoint.
6. Sensitive data shall not be exposed in logs, errors or tests.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

## 5.5 Availability Requirements

### AVL-001: Agent Reconnection

**Requirement:**
The backend shall accept agent reconnections automatically after an outage.

**Acceptance Criteria:**
1. The backend shall accept agent reconnections after a network or backend outage.
2. A reconnecting agent shall authenticate with its existing identity and shall not be required to re-register.
3. A reconnecting agent shall not create a duplicate device profile.
4. The connection shall be kept alive, and connection loss shall be detected within 60 seconds.
5. If the primary transport is unavailable, the agent shall use the defined fallback transport.
6. Reconnection shall occur automatically without operator intervention.

**Priority: P1**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

### AVL-002: Backup and Restore (MVP)

**Requirement:**
The MVP shall back up durable platform state and shall support a tested restore within defined recovery objectives.

**Acceptance Criteria:**
1. Tenant, agent, incident, correlation and audit state shall be backed up periodically.
2. Backups shall be encrypted at rest and access-restricted.
3. A restore shall be demonstrated before MVP acceptance.
4. The MVP shall meet an RPO of 1 hour and an RTO of 4 hours for durable platform state.
5. Restored data shall preserve tenant isolation and audit integrity.

**Priority: P1**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

### AVL-003: High Availability and Disaster Recovery (Production)

**Requirement:**
The production release shall meet its availability target without a single point of failure and shall support disaster recovery within defined objectives.

**Acceptance Criteria:**
1. Ingestion, detection, enrichment, scoring, incident and console services shall have no single point of failure.
2. A service-instance failure shall not lose events beyond an RPO of 15 minutes.
3. Failover shall occur without manual intervention within an RTO of 1 hour.
4. Disaster recovery shall be tested at least once before production release.
5. The platform shall enter a defined degraded mode when a dependency is unavailable.
6. Monthly availability shall be at least 99.9%, and availability, RPO and RTO shall be monitored and reported.

**Priority: P1**
**Release: Production**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

## 5.6 Auditability Requirements

### AUD-001: Detection Evidence Retention

**Requirement:**
The system shall keep the raw event, the normalized event, the matched rule IDs and versions, and the evidence for every detection.

**Acceptance Criteria:**
1. Every detection record shall keep the raw event.
2. Every detection record shall keep the normalized event.
3. Every detection record shall keep the matched pattern IDs.
4. Every detection record shall keep the template ID and version.
5. Every detection record shall keep the evidence references.
6. This data shall be kept even when the UI shows only part of it.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

### AUD-002: Incident Audit History

**Requirement:**
Incident updates, score changes and analyst decisions shall be recorded in an audit history.

**Acceptance Criteria:**
1. Incident updates shall be recorded.
2. Risk score changes shall be recorded.
3. Analyst decisions shall be recorded.
4. Evidence provenance shall be recorded.
5. The audit trail shall be retained according to the audit retention policy and shall not be used as the sole source of operational telemetry.
6. Agent registration and credential issuance, renewal and revocation shall be recorded for auditing.
7. Retroactive MITRE tagging and analyst-confirmed attribution shall be recorded in the incident audit history.

**Priority: P1**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

### AUD-003: Agent Local Log

**Requirement:**
The agent shall keep an encrypted, bounded local log that can be sent to the backend for debugging.

**Acceptance Criteria:**
1. The agent shall keep a size-bounded local diagnostic log on the endpoint.
2. The local log shall be encrypted at rest.
3. Authorized operators shall be able to retrieve the local log from the backend on demand.
4. In Fail-Passive Mode, the agent shall report its diagnostics state to the backend.

**Priority: P2**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

## 5.7 Maintainability Requirements

### MNT-001: Configuration-Driven Detection

**Requirement:**
Detection logic shall be changeable through declarative, versioned configuration without changing code.

**Acceptance Criteria:**
1. Detection scenarios shall be introduced through declarative, versioned configuration.
2. Detection scenarios shall be modified, enabled or disabled through configuration, without changing application code.
3. Suspicious indicators in patterns shall be updatable without changing or redeploying the template logic.
4. A new template shall be addable dynamically without affecting existing templates.
5. Templates and patterns shall each carry a version number.
6. New event sources, patterns and correlation scenarios shall be addable through configuration, without redesigning the pipeline.

**Priority: P1**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

### MNT-002: Shared Versioned Contracts

**Requirement:**
All components shall use the same versioned message formats, and changes shall be checked for compatibility.

**Acceptance Criteria:**
1. All backend services shall use the same published, versioned contracts.
2. A single authoritative contract version shall be identifiable for each message type.
3. Contract validation shall verify schema correctness before release.
4. Contract validation shall verify producer and consumer compatibility.
5. Services shall exchange a single versioned processing envelope; each stage shall add its results without mutating inputs or prior stage outputs.

**Priority: P1**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

### MNT-003: Independent Deployment

**Requirement:**
Each service shall be independently deployable.

**Acceptance Criteria:**
1. Each service shall be independently deployable and versioned.
2. A change to a detection or correlation template shall not require changes to unrelated configurations.
3. Upgrading one service shall not require redeploying unrelated services.
4. Failure or restart of one service shall not require restarting unrelated services beyond the availability target.
5. Notification delivery shall be isolated so its failure does not block detection or incident creation.

**Priority: P2**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

## 5.8 Cost Requirements

### CST-001: MVP Running Cost

**Requirement:**
MVP running cost shall be within $80 to $120 per month at the MVP scale.

**Acceptance Criteria:**
1. The MVP operating cost shall be between $80 and $120 per month at 100 endpoints under the reference workload.
2. The cost target shall be met while satisfying the MVP performance, reliability and security requirements.
3. Monthly cost shall be attributable by component and by tenant.
4. A cost projection to production scale shall be documented before production release.

**Priority: P1**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

## 5.9 Observability Requirements

### OBS-001: Operational Telemetry

**Requirement:**
The platform shall emit structured operational telemetry sufficient to diagnose ingestion, detection, enrichment, scoring, notification and agent-connectivity behaviour.

**Acceptance Criteria:**
1. Logs shall be structured and shall include timestamp, severity, service, tenant context where permitted, and trace identifier.
2. Metrics shall cover ingestion rate, processing latency, failure rate, queue or delivery depth, detection output, enrichment availability and notification outcomes.
3. Distributed traces shall allow an event to be followed across service boundaries using the trace identifier.
4. Operational telemetry shall not contain secrets or unnecessary personal data.
5. Operational telemetry shall be retained according to a defined retention policy.

**Priority: P1**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

### OBS-002: Pipeline Health and Alerting

**Requirement:**
The platform shall monitor pipeline health and alert authorized operators when processing is degraded or failing.

**Acceptance Criteria:**
1. The platform shall detect ingestion lag, processing failures, dead-letter growth, enrichment degradation, notification failure and agents that are offline or stale.
2. Alert thresholds shall be configurable.
3. Operational health shall be exposed to authorized administrators.
4. Alerts shall identify the affected service, tenant scope where applicable, and observed condition.
5. Alert delivery failure shall not suppress the underlying health state.

**Priority: P1**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

### OBS-003: Operational Telemetry and Audit Separation

**Requirement:**
Operational telemetry shall be kept separate from durable security audit records.

**Acceptance Criteria:**
1. Operational telemetry and audit records shall have separate storage, retention and access controls.
2. Operational telemetry shall not be used as the sole record of a security-relevant action.
3. Audit records shall be immutable and retained according to the audit retention policy.
4. Access to audit records shall itself be audited.
5. Operational telemetry shall not contain secrets or unnecessary personal data.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### OBS-004: ATT&CK Coverage Metric Hygiene

**Requirement:**
ATT&CK coverage reporting and dashboards shall exclude non-MITRE operational activity so that coverage metrics reflect only MITRE-mapped and analyst-confirmed activity.

**Acceptance Criteria:**
1. ATT&CK coverage metrics shall count only findings classified as MITRE-mapped or confirmed by an analyst.
2. Findings classified as `policy_violation`, `health`, `operational` or `anomaly` shall be excluded from ATT&CK coverage metrics.
3. Non-MITRE activity volumes shall remain reportable separately.
4. The classification source and ATT&CK data version used for coverage reporting shall be identifiable.
5. Changes to coverage calculation shall be versioned and traceable.

**Priority: P1**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-25

---

## 5.10 Design Decisions Intentionally Out of Scope

The following decisions are *how* the requirements are satisfied and shall be made in design,
not fixed as acceptance criteria in this document:

1. Agent-to-backend transport protocol and fallback mechanism.
2. Agent local buffer engine, encryption provider and key-storage API.
3. Backend service decomposition, process topology and container packaging.
4. Message broker, cold-storage engine and relational database product selection.
5. Correlation partitioning key, state store and cache strategy.
6. Cryptographic algorithms and password-hashing algorithm selection (within the constraints in §5.4).
7. Retry, backoff, dead-letter and replay mechanics.
8. Detection content file format, schema and operator registry.
9. Selection of the MVP cloud provider and managed services.
10. Reference endpoint hardware and reference workload profiles used for performance measurement.

Design decisions 1–9 shall be recorded as design records at the Architecture gate; measurement
profiles in 10 shall be documented before performance acceptance.
