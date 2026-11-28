# MDR Glossary

Version: 0.2
Status: APPROVED - ALL PHASES
Gate 1 Approval: 2026-11-18
Scope: Shared vocabulary for the Windows MVP and the planned platform expansion.

## Data Layers

- **Bronze (raw source):** The unmodified telemetry payload emitted by the OS source, such as a raw Windows Event Log record or an ETW event payload, before agent transformation.
- **Silver (agent transport):** The canonical agent-produced payload that carries the Bronze payload plus tenant, agent, device, event identity, event time, source provenance, priority, schema version and idempotency information.
- **Gold (normalized):** The backend-produced OCSF event, wrapped in a processing envelope with an immutable `ocsf_event` and a mutable `pipeline_context`.
- **Unmapped event:** An event that cannot be represented by the selected OCSF event class; it is explicitly identified and preserved rather than silently discarded.

## Detection and Correlation

- **Template:** Versioned, declarative detection configuration that can be changed without application code deployment.
- **Event Template:** Validates incoming Gold event types and required attributes. Contains no routing or detection logic.
- **Pattern Map:** Routes Event Templates to Pattern Templates only.
- **Pattern Template:** Evaluates stateless, event-level conditions against the immutable Gold OCSF event and emits a direct detection, a correlation signal, or both.
- **Correlation Map:** Routes pattern matches to Correlation Templates only.
- **Correlation Template:** Evaluates stateful multi-event sequence, threshold, time-window, ordering, duplicate and clock-drift rules.
- **Detection:** A single-event determination produced by a Pattern Template.
- **Correlation signal:** A pattern output intended as input to a Correlation Template rather than as a standalone detection.
- **DetectionFinding:** The single contract consumed by the Incident Builder, whether the trigger was a Pattern Template or a Correlation Template.
- **Incident:** The consolidated, investigation-level record built from one or more findings.

## Scoring, Confidence and Enrichment

- **Detection confidence:** How strongly the observed evidence supports the detection condition. Distinct from ATT&CK mapping confidence and from risk score.
- **MITRE mapping confidence:** How strongly the evidence supports the assigned ATT&CK tactic or technique.
- **Risk score:** The deterministic, configuration-driven score with severity, contributing factors and evidence references.
- **Evidence categories:** The four required enrichment outputs — `confirmed_observations`, `evidence_supported_interpretations`, `hypotheses` and `missing_evidence`.
- **RAG:** Retrieval-augmented generation used for MITRE ATT&CK context and investigation guidance; non-blocking and never the authoritative risk calculator.
- **ATT&CK data version:** The identifiable version of the MITRE ATT&CK knowledge base used for a mapping or explanation.

## Messaging and Reliability

- **Idempotency key:** A stable identifier that allows retries and replays to be deduplicated.
- **At-least-once delivery:** Delivery guarantee in which a message may be redelivered and must be deduplicated by the consumer.
- **Dead-letter queue (DLQ):** Isolation store for events that cannot be processed after the configured retry policy, retained for diagnosis and authorized replay.
- **Trace identifier:** Identifier that allows one event to be followed from ingestion through normalization, detection, enrichment, scoring, incident creation and notification.
- **RPO (recovery point objective):** Maximum acceptable data loss measured in time.
- **RTO (recovery time objective):** Maximum acceptable time to restore service after failure.
- **Fail-Passive Mode:** Agent operating state in which telemetry delivery has repeatedly failed; the agent reduces load, preserves its local buffer and reports diagnostics rather than degrading the endpoint.

## Platform and Operations

- **Tenant:** The isolation boundary for data, configuration, users and agents.
- **Agent:** The endpoint component that collects Bronze telemetry, produces Silver payloads, buffers locally and transmits to the backend.
- **Enrollment credential:** A scoped, time-bounded, single-use credential used to enroll an agent into a tenant.
- **Enrollment token:** An enrollment credential presented by an agent to enroll into a tenant.
- **Device profile:** The endpoint device attributes collected and maintained by the agent and backend, such as hostname, network identifiers, operating system and hardware information.
- **Agent operational health:** The operating condition of an agent, including resource use and collection status, distinct from connectivity status.
- **Operational telemetry:** Logs, metrics and traces used to operate the platform; separate from audit records.
- **Audit record:** Durable, immutable record of a security-relevant or administrative action.
- **Pipeline context:** The mutable part of the Gold envelope that holds detection, enrichment, scoring and incident-builder outputs without modifying `ocsf_event`.

## Role Catalogue

| Role | Scope | Primary capabilities |
| :--- | :--- | :--- |
| Platform Administrator | Platform-wide, authorized tenants | Tenant provisioning, platform configuration, tenant access |
| MSP Administrator | Assigned customer tenants | Delegated tenant administration and monitoring |
| Tenant Administrator | Own tenant | Tenant configuration, users, notification and retention settings |
| SOC Analyst | Own tenant | Incident investigation, assignment, notes, status, closure |
| Read-Only Analyst | Own tenant | View incidents, evidence, agents and reports |
| Detection-Content Administrator | Platform-wide or assigned tenants | Validate, activate and roll back detection content |

Roles are deny-by-default; cross-tenant access requires explicit assignment. This catalogue is
the single reference for UI-003, IAM-004 and API-001.

## Requirement Identifier Families

| Prefix | Document |
| :--- | :--- |
| MDR | `MDR_Product_Requirements.md` |
| AGT | `components/AGT_Endpoint_Agent_Requirements.md` |
| BKD | `components/BKD_Backend_Requirements.md` |
| NRM | `components/NRM_Normalization_Requirements.md` |
| DET | `components/DET_Detection_Requirements.md` |
| COR | `components/COR_Correlation_Requirements.md` |
| RSK | `components/RSK_Risk_Scoring_Requirements.md` |
| MIT | `components/MIT_AI_Enrichment_Requirements.md` |
| INC | `components/INC_Incident_Requirements.md` |
| NTF | `components/NTF_Notification_Requirements.md` |
| UI | `components/UI_Console_Requirements.md` |
| API | `components/API_Console_API_Requirements.md` |
| IAM | `components/IAM_Tenancy_Identity_Requirements.md` |
| DAT | `components/DAT_Data_Lifecycle_Requirements.md` |
| PRF, SCL, REL, SEC, AVL, AUD, MNT, CST, OBS | `components/MDR_NFR_Requirements.md` |
| UC | Use cases in `MDR_Product_Requirements.md` |

## Status and Priority

- **P0:** Must work for the MVP to be accepted.
- **P1:** Required for the MVP release; deferrable only through an approved, recorded scope exception.
- **P2:** Desirable; may be reduced without affecting MVP acceptance.
- **Priority rule:** a P0 product requirement is gated only by its P0 component requirements; P1 component requirements are MVP-scope supporting requirements and must not gate that product requirement's acceptance.
- **Draft:** Not yet approved at Gate 1.
- **Release:** `MVP`, `Production` or `Future`.
