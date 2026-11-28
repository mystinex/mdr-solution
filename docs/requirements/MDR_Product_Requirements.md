MDR (MANAGED DETECTION AND RESPONSE) - REQUIREMENTS DOCUMENT

**Document Control**

| Field | Value |
| :--- | :--- |
| Version | 0.2 |
| Status | APPROVED - ALL PHASES |
| Gate 1 Approval | 2026-11-18 |
| Baseline | Requirement baseline 0.2 (post gap review) |
| Owner | Product Requirements |
| Approvers | Product Owner, Security Lead, Engineering Lead |
| Change summary | HOW content removed; broken links fixed; missing requirement domains added (API, IAM, data lifecycle, observability, AI governance); scope and priority contradictions resolved; detection workflow, MVP telemetry scope and role model aligned; glossary and traceability matrix added |

Individual requirement records are `Status: APPROVED - ALL PHASES`; Gate 1 Approval was
recorded on 2026-11-18.

---
# 1. PRODUCT OVERVIEW

---

## 1.1 Solution Overview

The MDR (Managed Detection and Response) solution provides continuous security monitoring across heterogeneous enterprise and cloud environments, including endpoints, servers, network appliances and application infrastructure.
It collects, processes and analyzes security telemetry in near real-time to identify suspicious activities, detect potential threats, correlate related security events, assess risk and generate actionable security incidents.

The overall product vision supports three approaches to threat response and remediation:
Automated response: Automatically respond to predefined, deterministic threats using configured security policies and workflows.
Manual response: Enable security analysts to investigate and remediate threats requiring human judgment.
Hybrid response: Combine automated actions with human-in-the-loop investigation and approval for complex, uncertain or high-impact threats, supported by managed security services.

## 1.2 Problem Statement

Organizations operate diverse IT environments, including Windows and Linux endpoints, on-premises and cloud servers, network infrastructure, and application servers.
These systems continuously generate large volumes of security telemetry. Monitoring these events independently makes it difficult for security teams to identify suspicious activities, correlate related events, and detect potential threats early.

Traditional security monitoring often relies on predefined alerts and manual investigation, resulting in missed threats, delayed detection, alert fatigue, and increased investigation effort.

The MDR solution addresses these challenges by collecting security telemetry across heterogeneous IT environments, normalizing events into a common format, detecting suspicious activities through configurable rules and event correlation, and enriching detections with MITRE ATT&CK intelligence.
It evaluates risk and generates actionable security incidents with supporting evidence and investigation guidance.

## 1.3 Product Vision

To provide a unified, intelligent and proactive security platform that continuously monitors enterprise and cloud environments,
detects and prioritizes cyber threats, and enables effective response and remediation through automation, human expertise, or a combination of both

## 1.4 Business Objectives

- **1.4.1 Lightweight Security Monitoring:** Collect security telemetry across diverse IT environments with minimal resource consumption.
- **1.4.2 Faster Threat Detection:** Identify suspicious activities and potential threats in near real-time.
- **1.4.3 Effective Incident Response:** Enable manual and human-assisted response workflows; automated remediation is outside the MVP scope.
- **1.4.4 Intelligent Threat Analysis:** Provide evidence-based threat insights and investigation guidance.
- **1.4.5 Cost-Effective Operations:** Deliver security monitoring and detection capabilities with affordable infrastructure and operational costs.
- **1.4.6 Platform Extensibility:** Build an endpoint-agnostic architecture that can support additional operating systems, infrastructure and telemetry sources.

## 1.5 Target users

- **1.5.1 Operational users:** IT Administrators, SOC Analysts and Security Operations Teams.
- **1.5.2 Governance users:** Security Officers and Compliance Auditors.

## 1.6 Business Value

**1.6.1 Faster threat detection:**
Reduces the time threats remain undetected.

**1.6.2 Reduced investigation effort:**
Provides evidence, threat context and investigation guidance, reducing manual analysis.

**1.6.3 Improved security visibility:**
Offers centralized monitoring across heterogeneous IT environments.

**1.6.4 Cost-effective security:**
Makes security monitoring more accessible without excessive infrastructure costs.

**1.6.5 Improved response effectiveness:**
Helps security teams prioritize incidents and take appropriate action.

**1.6.6 Scalability and extensibility:** Supports changing infrastructure and growing security requirements.

---
# 2. PRODUCT SCOPE

---

## 2.1 MVP SCOPE

### 2.1.1 Platform and Deployment
**Supported Platform:** Windows 10 and Windows 11 endpoints only.
**Target Scale:** 100 concurrently connected endpoints
**Deployment:** Initial deployment shall support the MVP scale with a documented migration path towards scalable production infrastructure.
**Multi-tenancy:** Support multiple customer tenants with logical data isolation and controlled administrative access.

### 2.1.2 MDR Processing Lifecycle

The MVP will implement the following end-to-end security monitoring and incident management workflow:

Collection → Normalization → Detection and Correlation → Enrichment and Risk Assessment → Investigation and Response

**Collection:** Collect endpoint telemetry and device information.

**Normalization:** Normalize collected telemetry into the pinned OCSF event format and validate the resulting Gold event envelope.

**Detection and Correlation:** Identify suspicious activities using configured detection content and correlate related events.

**Enrichment and Risk Assessment:** Enrich detections and correlation results with MITRE ATT&CK context, supporting evidence, risk scoring and investigation guidance.

**Investigation and Response:** Generate actionable incidents, notify security teams and support analyst-led investigation and manual remediation.

### 2.1.3 Endpoint Agent and Telemetry

The Windows agent will collect device information and security telemetry, including:

- Device profile and system information.
- Process creation and execution events.
- Authentication and security audit events.
- Registry modifications.
- Service and scheduled-task changes required by the approved detection scenarios.
- USB device connection and removable storage connection activity (data-transfer detection is outside MVP).
- Windows Security and Microsoft Defender events.
- Network connection and DNS activity.

Telemetry sources outside MVP scope are Windows Firewall, application installation and USB data-transfer telemetry (see §2.2). Telemetry collection capabilities will be implemented incrementally based on the priority of the initial detection use cases.

### 2.1.4 Monitored Environment

The MVP will support enterprise-managed Windows 10 and Windows 11 endpoints used by:

- On-premises enterprise users.
- Work-from-home (WFH) users accessing enterprise resources through managed devices.

### 2.1.5 Target Users

- IT Administrators.
- Security Operations Team / SOC Analysts.
- Managed Service Administrators.

### 2.1.6 Notifications

- Microsoft Teams integration for incident and security alert notifications.
- Notifications triggered based on configured incident severity and status.

### 2.1.7 Incident Investigation and Response

- Provide incident details, detection evidence and supporting security context.
- Provide MITRE ATT&CK mapping and investigation recommendations.
- Support risk-based incident prioritization.
- Enable analysts to investigate incidents, update incident status, record findings and track remediation actions.
- Support manual remediation through existing endpoint management and security tools.

Automated endpoint remediation is outside the initial MVP scope.

### 2.1.8 Management Console

Provide a web-based console with two administrative views:

- **Tenant View:** Display connected endpoint agents, agent health/status and security incidents belonging to the tenant.
- **Managed Service Admin View:** Enable MSP administrators to manage and monitor multiple tenants, with controlled access to tenant-level information.

### 2.1.9 Platform Extensibility

- Support incremental addition of telemetry sources and security detection and correlation capabilities.
- Support reliable event processing and provide visibility into platform and agent operational status.

## 2.2 Future releases / Production Scope

The following capabilities are planned for future releases beyond the initial MDR MVP. These enhancements will expand platform coverage, scalability, deployment flexibility and advanced security operations capabilities.

### 2.2.1 Expanded Security and Compliance Capabilities
- Compliance monitoring, audit evidence collection and compliance reporting.
- Security posture assessment and policy compliance monitoring.
- Advanced SOC capabilities, including threat hunting, case management and investigation workflows.
- Advanced incident response orchestration and automated remediation.

### 2.2.2 Multi-Platform and Infrastructure Support
- macOS and Linux endpoints.
- Windows and Linux servers.
- Network appliances and infrastructure devices.
- Cloud workloads and application infrastructure.
- Cloud identity and access management telemetry.
- Windows Firewall telemetry.
- Application installation and software inventory telemetry.
- USB data-transfer telemetry.
- Additional security telemetry sources and platform integrations.

### 2.2.3 Enterprise Scalability and High Availability
- Scale from the initial 100 endpoints to 1,000 and subsequently 10,000+ endpoints.
- Support increased event ingestion rates, concurrent tenants and distributed processing.
- Introduce horizontal scaling, high availability, fault tolerance and resilient data processing.
- Optimize infrastructure utilization, event retention and operational costs.

### 2.2.4 Multi-Cloud and Flexible Deployment
- Support deployment across Microsoft Azure, AWS and Google Cloud Platform (GCP).
- Support customer-managed on-premises infrastructure.
- Support hybrid cloud and customer-controlled deployment environments.
- Provide portable and modular deployment architecture across supported environments.

### 2.2.5 Advanced AI and Model Flexibility
- Support fine-tuned models for security-specific analysis and investigation.
- Support locally hosted and privately deployed AI models.
- Integrate multiple commercial and open-source model providers.
- Provide model-provider-independent integration and configuration.
- Introduce model evaluation, version management, performance monitoring and governance.

These capabilities will be prioritized based on customer requirements, product maturity, infrastructure readiness and business objectives.

## 2.3 Out of scope for MVP
- Mac, Linux and network appliance monitoring
- Mobile device monitoring
- Kernel-level driver
- Fully automated response
- Customer on-prem deployment
- Advanced threat hunting
- Behavioral ML anomaly detection
- Large-scale distributed deployment
- Advanced compliance reporting

---
# 3. SYSTEM CONTEXT

---

## 3.1 Components inside the product

The MDR solution consists of four major runtime components that work together to collect security telemetry, identify potential threats, support investigations and enable security teams to respond. Cross-cutting requirement areas are listed in §3.1.5.

### 3.1.1 Windows Endpoint Agent
A lightweight agent installed on each monitored Windows endpoint.

Responsibilities:
- Collect device profile and configured security telemetry.
- Package and securely transmit collected events to the MDR backend.
- Maintain secure communication with the backend.
- Receive authorized configuration updates and supported response commands.
- Maintain local buffering during temporary connectivity interruptions.

### 3.1.2 MDR Backend
The central service responsible for endpoint connectivity, agent management, tenant management and event ingestion.

Responsibilities:
- Establish and manage secure connections with endpoint agents.
- Authenticate and authorize registered agents.
- Manage tenant, agent and device information.
- Receive and validate incoming telemetry.
- Deliver validated events to the detection pipeline for further processing.
- Manage agent configuration and supported command delivery.

### 3.1.3 Detection Pipeline
The security analysis component responsible for processing telemetry and generating actionable security findings and incidents.

Responsibilities:
- Normalize incoming telemetry into the OCSF event format.
- Validate and route events for configured detection rules.
- Perform event-level detection and multi-event correlation.
- Enrich detections with MITRE ATT&CK intelligence.
- Evaluate risk scores using configured scoring policies.
- Build incidents with supporting evidence and investigation recommendations.
- Publish actionable incidents for downstream consumption.

### 3.1.4 Analyst Console
A web-based management and investigation interface for IT administrators and security operations teams.

Responsibilities:
- Display registered tenants, connected agents and device information.
- Monitor agent connectivity and operational health.
- Display security findings and generated incidents.
- Provide incident details, supporting evidence, risk scores and investigation context.
- Enable analysts to update incident status and record investigation and remediation activities.
- Provide tenant-level and Managed Service Administrator views.

### 3.1.5 Cross-Cutting Requirement Areas
The following areas apply across the runtime components above:
- [Platform API (API)](./components/API_Console_API_Requirements.md) — authenticated, tenant-scoped console and integration APIs, including real-time updates.
- [Tenancy and Identity (IAM)](./components/IAM_Tenancy_Identity_Requirements.md) — tenant lifecycle, enrollment credentials, authentication, roles and delegated access.
- [Data Lifecycle (DAT)](./components/DAT_Data_Lifecycle_Requirements.md) — classification, retention, deletion, privacy, backup integrity and audit immutability.
- [Non-Functional Requirements](./components/MDR_NFR_Requirements.md) — performance, scale, reliability, security, availability, auditability, maintainability, cost and observability.
- [Glossary](./MDR_Glossary.md) and [Requirement Traceability Matrix](./MDR_Requirement_Traceability_Matrix.md).

## 3.2 Outside the product (external)
External Systems, Services and Dependencies

The MDR product interacts with the following external systems, services and data sources to provide security monitoring, threat analysis and incident management capabilities.

### 3.2.1 Windows Operating System Telemetry Sources
Operating-system-provided interfaces and telemetry sources consumed by the Windows endpoint agent.

- Windows Event Log.
- Event Tracing for Windows (ETW).
- Windows device notifications for USB and removable device activity.
- Other supported Windows telemetry interfaces as required.

### 3.2.2 Notification and Communication Services
External communication channels used to deliver security alerts and incident notifications.

- **MVP:** Microsoft Teams.
- **Future:** Slack and email notifications through SMTP or supported email services.

### 3.2.3 Large Language Model (LLM) Service
An external or privately hosted AI model service used to generate analyst-friendly incident explanations, summarize security context and provide investigation recommendations.
LLM-generated information will supplement deterministic detection and risk-scoring results and will not independently determine security findings or authoritative risk scores.

### 3.2.4 MITRE ATT&CK Knowledge Base
The MITRE ATT&CK framework provides the reference knowledge base for security tactics and techniques used to enrich detections and support investigation explanations.

### 3.2.5 Cloud Hosting Services
Cloud hosting services provide the infrastructure capabilities required for the MVP deployment; the specific provider is selected in design.

## 3.3 End-to-End MDR Workflow

The MDR solution follows an end-to-end security monitoring and incident management workflow:

3.3.1 **Telemetry Collection:** The Windows endpoint agent collects security telemetry from Windows Event Log, ETW and supported device notification interfaces.
3.3.2 **Secure Event Ingestion:** The agent securely transmits collected telemetry to the MDR backend, which authenticates the agent, validates incoming data and forwards events for processing.
3.3.3  **Event Normalization:** The detection pipeline normalizes incoming telemetry into the standard OCSF event format.
3.3.4 **Threat Detection and Correlation:** The pipeline evaluates normalized events against configured detection rules, identifies suspicious activities and correlates related events.
3.3.5 **Threat Enrichment and Risk Assessment:** Detected and correlated activities are enriched with relevant MITRE ATT&CK knowledge and evidence-grounded explanations, then assigned deterministic risk scores.
3.3.6 **Incident Generation:** The Incident Builder creates actionable incidents containing detection evidence, risk information and investigation recommendations.
3.3.7 **Investigation and Notification:** Incidents are presented in the Analyst Console and relevant notifications are delivered through configured channels. Analysts can investigate incidents and perform manual response activities.

## 3.4 Product Boundaries

The following boundaries define the responsibilities and operational limitations of the MDR solution.

3.4.1 Endpoint Agent Responsibilities
- The Windows endpoint agent is responsible for collecting, packaging and securely transmitting endpoint telemetry.
- The agent does not make authoritative security threat detection or incident classification decisions.

3.4.2 Centralized Detection and Analysis
- Security detection, event correlation, threat enrichment, risk scoring and incident generation are performed by the MDR backend.
- Detection decisions are based on configured detection rules, patterns, correlation logic and defined risk-scoring policies.

3.4.3 Tenant Data Isolation
- Each tenant's data must remain logically isolated across event processing, storage, incident management and application access.
- Users and administrators can access only the tenant data permitted by their assigned roles and privileges.

3.4.4 AI-Assisted Analysis
- LLM and RAG capabilities provide incident explanations, security context and investigation recommendations.
- AI-generated outputs do not independently determine authoritative threat detection results or risk scores.

3.4.5 Manual Response and Remediation
- The MVP enables security analysts to investigate incidents and perform manual remediation using approved tools and processes.
- Automated endpoint remediation and autonomous response orchestration are outside the initial MVP scope.

---
# 4. FUNCTIONAL REQUIREMENTS

---

## 4.1 High-Level Product Requirements

This section defines the high-level functional requirements of the MDR platform. Detailed requirements and acceptance criteria are maintained in separate component requirement documents.

### MDR-001: Endpoint Monitoring and Telemetry Collection

**Description:** The platform shall monitor registered Windows endpoints and collect relevant device, security and operational telemetry.

**Component References:**
- [Endpoint Agent (AGT)](./components/AGT_Endpoint_Agent_Requirements.md)
- [Backend Gateway (BKD)](./components/BKD_Backend_Requirements.md)
- [Event Normalization (NRM)](./components/NRM_Normalization_Requirements.md)

**Priority:** P0  
**Release:** MVP  
**Status:** APPROVED - ALL PHASES
**Gate 1 Approval:** 2026-11-18

### MDR-002: Event Ingestion and Normalization

**Description:** The platform shall reliably ingest endpoint telemetry, validate event data and normalize supported events into a standardized format for security analysis.

**Component References:**
- [Backend Gateway (BKD)](./components/BKD_Backend_Requirements.md)
- [Event Normalization (NRM)](./components/NRM_Normalization_Requirements.md)

**Priority:** P0  
**Release:** MVP  
**Status:** APPROVED - ALL PHASES
**Gate 1 Approval:** 2026-11-18

### MDR-003: Security Threat Detection

**Description:** The platform shall analyze normalized security events and identify suspicious activities and potential security threats using configurable detection definitions.

**Component References:**
- [Event Normalization (NRM)](./components/NRM_Normalization_Requirements.md)
- [Detection (DET)](./components/DET_Detection_Requirements.md)

**Priority:** P0  
**Release:** MVP  
**Status:** APPROVED - ALL PHASES
**Gate 1 Approval:** 2026-11-18

### MDR-004: Multi-Event Correlation

**Description:** The platform shall correlate related detection results across endpoint activities to identify suspicious behavior that may not be evident from individual events.

**Component References:**
- [Detection (DET)](./components/DET_Detection_Requirements.md)
- [Correlation (COR)](./components/COR_Correlation_Requirements.md)

**Priority:** P0  
**Release:** MVP  
**Status:** APPROVED - ALL PHASES
**Gate 1 Approval:** 2026-11-18

### MDR-005: Risk Assessment and Prioritization

**Description:** The platform shall assess the risk associated with detected and correlated security activities and prioritize potential threats for investigation.

**Component References:**
- [Detection (DET)](./components/DET_Detection_Requirements.md)
- [Correlation (COR)](./components/COR_Correlation_Requirements.md)
- [Risk Scoring (RSK)](./components/RSK_Risk_Scoring_Requirements.md)

**Priority:** P0  
**Release:** MVP  
**Status:** APPROVED - ALL PHASES
**Gate 1 Approval:** 2026-11-18

### MDR-006: Threat Intelligence and Explanation

**Description:** The platform shall provide relevant threat context and evidence-based explanations for detected security activities using the MITRE ATT&CK framework, and shall explicitly classify activity that cannot be reliably mapped as non-MITRE.

**Component References:**
- [Detection (DET)](./components/DET_Detection_Requirements.md)
- [MITRE ATT&CK Explanation (MIT)](./components/MIT_AI_Enrichment_Requirements.md)

**Priority:** P0  
**Release:** MVP  
**Status:** APPROVED - ALL PHASES
**Gate 1 Approval:** 2026-11-18

### MDR-007: Incident Generation and Investigation

**Description:** The platform shall generate security incidents from relevant detection results and provide supporting evidence, risk information and investigation context. It shall preserve automated non-MITRE classification and support retroactive analyst-confirmed MITRE attribution with an immutable audit trail.

**Component References:**
- [Detection (DET)](./components/DET_Detection_Requirements.md)
- [Correlation (COR)](./components/COR_Correlation_Requirements.md)
- [Risk Scoring (RSK)](./components/RSK_Risk_Scoring_Requirements.md)
- [MITRE ATT&CK Explanation (MIT)](./components/MIT_AI_Enrichment_Requirements.md)
- [Incident Builder (INC)](./components/INC_Incident_Requirements.md)

**Priority:** P0  
**Release:** MVP  
**Status:** APPROVED - ALL PHASES
**Gate 1 Approval:** 2026-11-18

### MDR-008: Security Notifications

**Description:** The platform shall notify authorized users about relevant security incidents and alerts through supported notification channels.

**Component References:**
- [Incident Builder (INC)](./components/INC_Incident_Requirements.md)
- [Notification (NTF)](./components/NTF_Notification_Requirements.md)

**Priority:** P0  
**Release:** MVP  
**Status:** APPROVED - ALL PHASES
**Gate 1 Approval:** 2026-11-18

### MDR-009: Analyst Visibility and Administration

**Description:** The platform shall provide authorized users with visibility into endpoint health, device information and security incidents within their permitted scope.

**Component References:**
- [Backend Gateway (BKD)](./components/BKD_Backend_Requirements.md)
- [Incident Builder (INC)](./components/INC_Incident_Requirements.md)
- [Analyst Console (UI)](./components/UI_Console_Requirements.md)
- [Platform API (API)](./components/API_Console_API_Requirements.md)

**Priority:** P0  
**Release:** MVP  
**Status:** APPROVED - ALL PHASES
**Gate 1 Approval:** 2026-11-18

### MDR-010: Platform API

**Description:** The platform shall expose authenticated, tenant-scoped APIs for console incident, agent, device and configuration operations.

**Component References:**
- [Platform API (API)](./components/API_Console_API_Requirements.md)
- [Analyst Console (UI)](./components/UI_Console_Requirements.md)
- [Backend Gateway (BKD)](./components/BKD_Backend_Requirements.md)

**Priority:** P0  
**Release:** MVP  
**Status:** APPROVED - ALL PHASES
**Gate 1 Approval:** 2026-11-18

### MDR-011: Tenant, Identity and Access Management

**Description:** The platform shall support tenant provisioning, enrollment-token lifecycle, user authentication, role-based authorization and delegated administration across tenants.

**Component References:**
- [Tenancy and IAM (IAM)](./components/IAM_Tenancy_Identity_Requirements.md)
- [Backend Gateway (BKD)](./components/BKD_Backend_Requirements.md)
- [Analyst Console (UI)](./components/UI_Console_Requirements.md)

**Priority:** P0  
**Release:** MVP  
**Status:** APPROVED - ALL PHASES
**Gate 1 Approval:** 2026-11-18

### MDR-012: Data Lifecycle, Retention and Privacy

**Description:** The platform shall retain, archive, delete and protect tenant data according to defined retention and privacy requirements across raw, normalized, detection, incident and audit records.

**Component References:**
- [Data Lifecycle (DAT)](./components/DAT_Data_Lifecycle_Requirements.md)
- [Event Normalization (NRM)](./components/NRM_Normalization_Requirements.md)
- [Incident Builder (INC)](./components/INC_Incident_Requirements.md)

**Priority:** P0  
**Release:** MVP  
**Status:** APPROVED - ALL PHASES
**Gate 1 Approval:** 2026-11-18

### MDR-013: Operational Observability and Event Replay

**Description:** The platform shall expose operational telemetry for ingestion, detection, enrichment, scoring, notification and agent connectivity, and shall support dead-letter handling and replay of failed events. ATT&CK coverage metrics shall exclude non-MITRE operational activity.

**Component References:**
- [MDR Non-Functional Requirements](./components/MDR_NFR_Requirements.md) (OBS-001 to OBS-004, REL-006)
- [Backend Gateway (BKD)](./components/BKD_Backend_Requirements.md)

**Priority:** P1  
**Release:** MVP  
**Status:** APPROVED - ALL PHASES
**Gate 1 Approval:** 2026-11-18

### MDR-014: Evidence-Grounded AI Governance

**Description:** AI-assisted analysis shall remain optional and non-blocking, shall distinguish confirmed observations from interpretations and hypotheses, and shall never determine authoritative detection or risk outcomes. It shall explicitly classify findings that cannot be mapped as non-MITRE.

**Component References:**
- [MITRE ATT&CK Explanation (MIT)](./components/MIT_AI_Enrichment_Requirements.md)
- [Risk Scoring (RSK)](./components/RSK_Risk_Scoring_Requirements.md)

**Priority:** P1  
**Release:** MVP  
**Status:** APPROVED - ALL PHASES
**Gate 1 Approval:** 2026-11-18

### MDR-015: Real-Time Console Updates

**Description:** The platform shall deliver incident and agent state changes to authorized console sessions without requiring manual refresh, including catch-up after reconnection.

**Component References:**
- [Platform API (API)](./components/API_Console_API_Requirements.md)
- [Analyst Console (UI)](./components/UI_Console_Requirements.md)
- [Backend Gateway (BKD)](./components/BKD_Backend_Requirements.md)

**Priority:** P1  
**Release:** MVP  
**Status:** APPROVED - ALL PHASES
**Gate 1 Approval:** 2026-11-18

### MDR-016: Cloud Identity and Access Monitoring

**Description:** The platform shall monitor cloud identity and access activity for authorized tenants in a future release, including cloud authentication, authorization, role and permission changes, policy changes, credential changes and privileged access.

**Component References:**
- Component-level requirements: To be defined when the use case enters an approved release scope.

**Priority:** P1  
**Release:** Future  
**Status:** APPROVED - ALL PHASES
**Gate 1 Approval:** 2026-11-18

---

# 5. NON-FUNCTIONAL REQUIREMENTS

---

Non-functional requirements are maintained in a separate document to keep this product requirements document focused on functional capabilities.

**Reference:** [MDR Non-Functional Requirements](./components/MDR_NFR_Requirements.md)

All non-functional requirements, including their acceptance criteria, shall be maintained and reviewed in the referenced document.

---
# 6. USE CASES AND WORKFLOWS

---

## UC-01: Malware Detection and Remediation Monitoring

**Objective:**
Detect malware activity on monitored Windows endpoints and identify whether the malware was successfully remediated.

**Primary Actor:** Security Officer / SOC Analyst

**Preconditions:**
- Windows endpoint is registered and actively monitored.
- Microsoft Defender telemetry is enabled and available.

**Input:**
- Microsoft Defender events: 1116, 1117, 1118 and 1119.

**Expected Outcome:**
1. Generate a security detection when malware is identified.
2. Associate the detection with the affected device and available malware details.
3. Include the remediation action and its outcome where available.
4. Assign higher severity when remediation fails or a critical remediation error occurs.
5. Make the detection available for risk assessment and incident generation.

**Failure / Exception Scenarios:**
- Defender reports malware detection but remediation fails: raise a critical security alert.
- Malware is detected but remediation status is unavailable: retain the detection and indicate that remediation status is unknown.
- Multiple Defender events relate to the same malware activity: associate them with the same activity rather than treating each event as an unrelated threat.

**Acceptance Criteria:**
1. Malware detection generates a security detection.
2. Successful and failed remediation outcomes are distinguishable.
3. Failed remediation results in the configured higher severity.
4. The affected device and available malware evidence are included.
5. Detection and remediation information is traceable to the original events.

**Related Requirements:**
- MDR: MDR-003, MDR-005, MDR-007
- Component: AGT-004, AGT-008, BKD-005, NRM-003, DET-006, RSK-001, INC-001, INC-002, NTF-001

**Priority:** P0
**Release:** MVP
**Status:** APPROVED - ALL PHASES
**Gate 1 Approval:** 2026-11-18

---

## UC-02: Suspicious Login and Privilege Activity Detection

**Objective:**
Identify potentially suspicious authentication activity by correlating failed logins, successful logins and privileged access.

**Primary Actor:** Security Officer / SOC Analyst

**Preconditions:**
- Windows endpoint is registered and actively monitored.
- Relevant Windows Security Audit events are available.

**Input:**
- Event 4625 – Failed logon.
- Event 4624 – Successful logon.
- Event 4648 – Logon using explicit credentials.
- Event 4672 – Special privileges assigned to a new logon.
- Event 4740 – User account locked out.

**Expected Outcome:**
1. Identify suspicious login patterns involving related authentication events.
2. Associate relevant events using available account, source, device and time information.
3. Identify successful authentication following suspicious failed login activity.
4. Identify associated privileged access where applicable.
5. Provide the account, source, affected device, timestamps and supporting evidence.
6. Generate a detection and make it available for risk assessment and incident generation.

**Failure / Exception Scenarios:**
- Events arrive late or out of order: correlate related events using their occurrence times within the configured time window.
- Some events are missing: retain available evidence and avoid claiming that an incomplete sequence was fully observed.
- Events belong to different accounts, devices or tenants: do not incorrectly associate them.

**Acceptance Criteria:**
1. Failed and successful login activity can be identified.
2. Related authentication and privilege events can be correlated.
3. Correlation considers account, device, source and event occurrence time where available.
4. Late and out-of-order events are handled within the configured correlation window.
5. The detection includes supporting events and relevant account/source information.
6. Events from different tenants are never incorrectly correlated.

**Related Requirements:**
- MDR: MDR-003, MDR-004, MDR-005, MDR-007
- Component: AGT-004, BKD-005, NRM-003, NRM-006, DET-002, DET-003, COR-001, COR-002, COR-003, COR-004, RSK-001, INC-001, INC-002

**Priority:** P0
**Release:** MVP
**Status:** APPROVED - ALL PHASES
**Gate 1 Approval:** 2026-11-18

---

## UC-03: Account and Security Group Change Detection

**Objective:**
Identify potentially unauthorized account creation, account modifications and changes to sensitive security groups.

**Primary Actor:** Security Officer / SOC Analyst / Compliance Auditor

**Preconditions:**
- Windows endpoint is registered and actively monitored.
- Relevant Windows Security Audit events are available.

**Input:**
- Event 4720 – User account created.
- Events 4722–4726 – Account enabled, password changed, password reset, account disabled and account deleted.
- Events 4728, 4729 – Member added to or removed from a global security group.
- Events 4732, 4733 – Member added to or removed from a local security group.
- Event 4738 – User account changed.
- Events 4741, 4742 – Computer account created or changed.
- Event 4756 – Member added to a universal security group.
- Event 4767 – User account unlocked.

**Expected Outcome:**
1. Identify account creation, modification, deletion and status changes.
2. Identify additions to or removals from security groups.
3. Highlight changes involving configured sensitive accounts and security groups.
4. Provide the affected account, initiating account, group and available change details.
5. Generate a security detection for changes that match configured suspicious activity conditions.

**Failure / Exception Scenarios:**
- Events contain incomplete account or group information: retain available evidence and identify missing information.
- Changes involve configured sensitive groups: apply the configured severity and detection criteria.
- Multiple events describe the same account modification activity: associate related events where applicable.

**Acceptance Criteria:**
1. Account creation, modification, deletion and status changes are identifiable.
2. Security group membership changes are identifiable.
3. Configured sensitive accounts and groups receive appropriate detection attention.
4. The affected account, initiating account and relevant group information are included where available.
5. Each detection is traceable to its supporting events.

**Related Requirements:**
- MDR: MDR-003, MDR-005, MDR-007
- Component: AGT-004, NRM-003, DET-006, RSK-001, INC-001, INC-002

**Priority:** P0
**Release:** MVP
**Status:** APPROVED - ALL PHASES
**Gate 1 Approval:** 2026-11-18

---

## UC-04: Persistence Mechanism Detection

**Objective:**
Identify potentially suspicious persistence mechanisms created through Windows services and scheduled tasks.

**Primary Actor:** Security Officer / SOC Analyst

**Preconditions:**
- Windows endpoint is registered and actively monitored.
- Relevant Windows Security and System telemetry is available.

**Input:**
- Event 4697 – Service installed.
- Event 4698 – Scheduled task created.
- Event 4700 – Scheduled task enabled.
- Event 4701 – Scheduled task disabled.
- Event 4702 – Scheduled task updated.
- Event 4688 – Process creation.
- System event 7045 – Service installed.

**Expected Outcome:**
1. Identify newly installed services and created scheduled tasks.
2. Identify changes to existing scheduled tasks.
3. Associate service or task activity with the executable or program it launches where available.
4. Include service/task name, executable path, initiating account and affected device where available.
5. Generate a detection when the activity matches configured suspicious behavior conditions.

**Failure / Exception Scenarios:**
- Service or task creation is detected but executable details are unavailable: generate the detection with available evidence and indicate missing details.
- Related process creation events arrive separately or later: associate them when sufficient correlation information is available.
- Legitimate administrative changes occur: apply configured detection conditions to avoid treating every service or task change as malicious.

**Acceptance Criteria:**
1. New service installations and scheduled task creation are identifiable.
2. Scheduled task modifications and enablement are identifiable.
3. Associated executable or launched process information is included where available.
4. The detection includes relevant device and account information.
5. Suspicious activity is distinguishable from ordinary system changes based on configured detection conditions.

**Related Requirements:**
- MDR: MDR-003, MDR-004, MDR-005, MDR-007
- Component: AGT-004, BKD-005, NRM-003, DET-006, COR-001, COR-002, RSK-001, INC-001, INC-002

**Priority:** P0
**Release:** MVP
**Status:** APPROVED - ALL PHASES
**Gate 1 Approval:** 2026-11-18

---

## UC-05: Windows Defender Protection Change Detection

**Objective:**
Identify changes to Microsoft Defender security protection that may weaken endpoint security.

**Primary Actor:** Security Officer / SOC Analyst

**Preconditions:**
- Windows endpoint is registered and actively monitored.
- Microsoft Defender telemetry is available.

**Input:**
- Event 5000 – Antimalware protection enabled.
- Event 5001 – Antimalware protection disabled.
- Event 5004 – Antimalware protection configuration changed.
- Event 5007 – Configuration changed.
- Events 5010–5013 – Defender protection-related events, including Tamper Protection activity.

**Expected Outcome:**
1. Identify when Defender protection is disabled or weakened.
2. Identify relevant changes to Defender security configuration.
3. Highlight changes that reduce endpoint protection.
4. Include the affected device, change details and available event evidence.
5. Generate a security detection with severity based on the significance of the change.

**Failure / Exception Scenarios:**
- Event 5013 indicates that Tamper Protection blocked a change: do not report the event as confirmation that protection was disabled.
- A configuration change is detected but its security impact is unknown: identify the change without automatically classifying it as protection being disabled.
- Protection is re-enabled after being disabled: preserve the original disabling activity and associate the recovery event where applicable.

**Acceptance Criteria:**
1. Defender protection enablement and disablement are distinguishable.
2. Relevant configuration changes are identifiable.
3. Tamper Protection blocked actions are not incorrectly reported as successful protection changes.
4. The detection includes the affected device and supporting evidence.
5. Changes that weaken protection receive appropriate severity based on configured criteria.

**Related Requirements:**
- MDR: MDR-003, MDR-004, MDR-005, MDR-007
- Component: AGT-004, BKD-005, NRM-003, DET-006, COR-001, RSK-001, INC-001, INC-002

**Priority:** P0
**Release:** MVP
**Status:** APPROVED - ALL PHASES
**Gate 1 Approval:** 2026-11-18

---

## UC-06: Windows Security Log Tampering Detection

**Objective:**
Identify attempts to clear Windows Security logs that could remove evidence of suspicious activity.

**Primary Actor:** Security Officer / SOC Analyst

**Preconditions:**
- Windows endpoint is registered and actively monitored.
- Windows Security Audit telemetry is available.

**Input:**
- Event 1102 – The audit log was cleared.

**Expected Outcome:**
1. Generate an immediate high-priority security detection when the Security log is cleared.
2. Classify the activity as a potential security log tampering event.
3. Include the affected device, initiating account and event timestamp where available.
4. Make the detection available for immediate incident generation and notification.

**Failure / Exception Scenarios:**
- The event arrives after a delay: preserve its original occurrence time and process it as a high-priority event.
- Initiating account information is unavailable: generate the detection using the available evidence.
- Repeated log-clearing events occur: preserve each occurrence and associate related activity where appropriate.

**Acceptance Criteria:**
1. Event 1102 generates a security detection.
2. The detection receives the configured P0 priority.
3. The event is not delayed by ordinary noncritical event processing.
4. Device, account and timestamp information are included where available.
5. The detection is available for incident generation and notification.

**Related Requirements:**
- MDR: MDR-003, MDR-005, MDR-007, MDR-008
- Component: AGT-004, AGT-008, BKD-005, NRM-003, DET-006, RSK-001, INC-001, INC-002, NTF-001

**Priority:** P0
**Release:** MVP
**Status:** APPROVED - ALL PHASES
**Gate 1 Approval:** 2026-11-18

---

## UC-07: Unsigned or Untrusted Application Installation Detection

**Objective:**
Identify installations of applications that do not meet configured software trust or security requirements.

**Primary Actor:** IT Administrator / Security Officer

**Preconditions:**
- Windows endpoint is registered and actively monitored.
- Application installation telemetry and the required application trust information are available.

**Input:**
- Windows application installation events.
- Available application publisher, digital signature, installation path and application identity information.
- Configured application trust criteria, such as approved publishers, trusted signatures or application allowlists.

**Expected Outcome:**
1. Identify newly installed applications.
2. Evaluate application trust using configured criteria.
3. Identify unsigned applications and applications from untrusted publishers or sources.
4. Include application name, publisher, installation path, affected device and initiating account where available.
5. Generate a security detection or notification when an installation violates configured trust criteria.

**Failure / Exception Scenarios:**
- Application installation is detected but signature or publisher information is unavailable: identify the application and indicate that its trust status could not be verified.
- An application has a valid signature but its publisher is not approved: evaluate it against configured trust criteria rather than automatically treating it as trusted.
- Installation is detected but does not complete successfully: distinguish attempted installation from successful installation.

**Acceptance Criteria:**
1. Application installations are identifiable.
2. Successful installations can be distinguished from failed or incomplete installations.
3. Unsigned and untrusted applications are distinguishable using configured trust criteria.
4. The detection includes available application and device details.
5. Authorized users can review the resulting detection or notification.

**Related Requirements:**
- MDR: MDR-001, MDR-003, MDR-007, MDR-008
- Component-level requirements: To be defined when the use case enters an approved release scope.

**Priority:** P1
**Release:** Future
**Status:** APPROVED - ALL PHASES
**Gate 1 Approval:** 2026-11-18

---

## UC-08: USB Device Connection Visibility

**Objective:**
Identify removable USB storage device connections and disconnections and make the observed activity available for investigation. Data-transfer detection is UC-09 and is outside the MVP.

**Primary Actor:** IT Administrator / Security Officer

**Preconditions:**
- Windows endpoint is registered and actively monitored.
- USB connection and disconnection telemetry is available.

**Input:**
- USB device connection and disconnection events.
- Removable storage device identification and device information.

**Expected Outcome:**
1. Identify USB storage device connections and disconnections.
2. Include device identity and device information where available.
3. Associate the activity with the affected endpoint, initiating user where available, and timestamps.
4. Distinguish connection activity from data transfer and do not infer a transfer from a connection.
5. Make the observed activity available for investigation.

**Failure / Exception Scenarios:**
- A USB device is connected but no transfer telemetry exists: report the connection only and do not classify it as a data transfer.
- Device identity or user information is incomplete: retain available evidence and indicate what is missing.
- A USB device is connected and disconnected quickly: preserve both observed timestamps.

**Acceptance Criteria:**
1. USB storage connection and disconnection activities are identifiable.
2. Device identity is included where available.
3. Connection activity is associated with the endpoint, user where available, and timestamps.
4. Connection events are not represented as file transfer activity.
5. Authorized users can review the observed connection activity.

**Related Requirements:**
- MDR: MDR-001, MDR-009
- Component: AGT-004, NRM-003, UI-001

**Priority:** P1
**Release:** MVP
**Status:** APPROVED - ALL PHASES
**Gate 1 Approval:** 2026-11-18

---

## UC-09: USB Data Transfer Detection

**Objective:**
Detect file transfers to removable USB storage for security monitoring and compliance investigation.

**Primary Actor:** Compliance Auditor / Security Officer

**Preconditions:**
- Windows endpoint is registered and actively monitored.
- USB device telemetry is available.
- Required file access auditing or equivalent telemetry is enabled for transfer detection.

**Input:**
- File access or write activity associated with removable storage.
- Connected USB device identification.
- Available file name, path, user and transfer information.

**Expected Outcome:**
1. Identify file write or copy activity to removable storage where telemetry supports it.
2. Associate transfer activity with the connected USB device, affected endpoint and initiating user where available.
3. Include device identity, file details and timestamps where available.
4. Generate a security detection or compliance notification based on configured monitoring policies.

**Failure / Exception Scenarios:**
- A transfer is detected but the file or user details are incomplete: retain available evidence and identify missing information.
- Transfer telemetry is unavailable: do not claim that no data transfer occurred; indicate that transfer activity could not be verified.
- Transfer activity is observed without an associated connection record: retain the activity and identify the missing association.

**Acceptance Criteria:**
1. File write or copy activity to removable storage is identifiable where supported by available telemetry.
2. Transfer activity is associated with the USB device, endpoint and user where available.
3. Device, user and file information are included where available.
4. Security or compliance notifications are generated according to configured policies.
5. Missing transfer telemetry does not result in an unsupported claim that no transfer occurred.

**Related Requirements:**
- MDR: MDR-001, MDR-003, MDR-007, MDR-008
- Component-level requirements: To be defined when the use case enters an approved release scope.

**Priority:** P1
**Release:** Future
**Status:** APPROVED - ALL PHASES
**Gate 1 Approval:** 2026-11-18

---

## UC-10: Cloud Identity and Access Activity Monitoring

**Objective:**
Monitor cloud identity and access activity to identify suspicious authentication, authorization and privilege changes across authorized tenant cloud environments.

**Primary Actor:** Security Officer / SOC Analyst

**Preconditions:**
- Tenant cloud identity telemetry is configured and available.
- The tenant has authorized monitoring of the applicable cloud environment.

**Input:**
- Cloud authentication and authorization activity.
- Cloud role, permission, policy and credential changes.
- Cloud privileged-access and identity lifecycle changes.

**Expected Outcome:**
1. Identify cloud identity and access activity for authorized tenants.
2. Associate activity with the tenant, cloud account or project and affected identity where available.
3. Identify suspicious authentication, privilege and access-management changes.
4. Provide available evidence, timestamps and affected identity context.
5. Make identified activity available for detection, risk assessment and incident generation.

**Failure / Exception Scenarios:**
- Cloud telemetry is unavailable: do not claim that no identity activity occurred; indicate that monitoring is incomplete.
- Identity or cloud-account context is missing: retain available evidence and identify what is missing.
- Activity from different tenants or cloud accounts is observed: do not incorrectly associate it.

**Acceptance Criteria:**
1. Cloud identity and access activity is identifiable for authorized tenants.
2. Activity is associated with the tenant, cloud account or project and affected identity where available.
3. Suspicious authentication, privilege and access-management changes are identifiable.
4. Available evidence, timestamps and identity context are included.
5. Activity is available for detection, risk assessment and incident generation.
6. Missing cloud telemetry does not result in an unsupported claim that no activity occurred.

**Related Requirements:**
- MDR: MDR-016
- Component-level requirements: To be defined when the use case enters an approved release scope.

**Priority:** P1
**Release:** Future
**Status:** APPROVED - ALL PHASES
**Gate 1 Approval:** 2026-11-18

---


