## 4.1 Endpoint Agent Requirements

### **AGT-001: Agent Installation, Upgrade and Removal (Codesigned Installer)**

**Requirement:**  
The agent shall support controlled installation, upgrade and removal on supported Windows endpoints using a codesigned installer in a future release.

**Acceptance Criteria:**
1. A future release shall provide an installer for agent installation, upgrade and removal.
2. The installer and agent installation artifacts shall be code-signed by the publisher.
3. The installer shall verify the publisher code signature before proceeding and shall reject installation or upgrade when the signature is missing or invalid.
4. Installation and upgrade shall require Windows administrator privileges.
5. Installation shall register the agent and its Windows service without requiring an interactive user session.
6. The installed agent version shall be identifiable locally and shall be reported to the backend when connectivity is available.
7. Upgrades shall preserve agent identity, credentials, active policy and buffered events.
8. A failed upgrade shall leave the previously working version operable.
9. Removal shall require Windows administrator privileges and shall remove agent credentials, buffered telemetry and local configuration.
10. Installation, upgrade and removal outcomes shall be recorded locally and reported to the backend when connectivity permits.

**Scope note:** MVP installation, start, stop, status and removal are provided through the command-line lifecycle defined in AGT-016.

**Priority: P0**
**Release: Future (codesigned installer)**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **AGT-002: Windows Agent Service**

**Requirement:**  
The agent shall run as a Windows service that starts automatically when the operating system starts.

**Acceptance Criteria:**
1. Successful agent installation shall register the agent as a Windows service.
2. The service shall start automatically during Windows startup.
3. The service shall operate in the background without requiring an interactive user session.
4. The service shall recover automatically from an unexpected termination according to the configured recovery policy.
5. The service shall report its running status and health to the backend when connectivity is available.
6. Authorized administrators shall be able to manually start, stop and restart the service through the supported management interface.
7. The service status shall be queryable by authorized administrators.
8. Manual service control actions shall be recorded for operational and audit purposes.
9. Service control session requirements are defined in AGT-016.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **AGT-003: Device Profile Collection**

**Requirement:**  
The agent shall collect and maintain the endpoint device profile, including hostname, IP address, MAC address, operating system version, hardware details and a unique device ID.

**Acceptance Criteria:**
1. The agent shall collect the hostname, IP address, MAC address and operating system version.
2. The agent shall collect available hardware information, including processor, memory and storage details.
3. The agent shall generate or obtain a unique device ID that remains consistent across agent service restarts.
4. The agent shall detect and update device profile changes, including hostname, IP address and MAC address changes.
5. The agent shall transmit the device profile to the backend during initial registration.
6. Subsequent profile changes shall be reported to the backend.
7. Missing or unavailable profile attributes shall not prevent the agent from registering successfully.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **AGT-004: Security and System Event Collection**

**Requirement:**  
The agent shall collect relevant endpoint security and system events from supported Windows telemetry sources, including Windows Event Log, Microsoft Defender, PowerShell and ETW.

**Acceptance Criteria:**
1. The agent shall collect supported process creation events.
2. The agent shall collect supported authentication and security audit events.
3. The agent shall collect Microsoft Defender detection and remediation events.
4. The agent shall collect registry, service, scheduled-task and USB connection activity required by the approved detection scenarios, according to the configured collection policy.
5. The agent shall support configurable event sources and event selection.
6. The agent shall preserve the original event information and source metadata required for backend normalization and investigation.
7. The agent shall handle unavailable or disabled event sources without crashing or interrupting other collection activities.
8. Collection of non-critical event sources shall be configurable to control endpoint resource consumption.

**Scope note:** Windows Firewall, application-installation and USB data-transfer telemetry are outside the MVP collection scope and are covered by future requirements.

**Priority: P0**
**Release: MVP (security, system, Defender, PowerShell, ETW, registry, service/task, DNS, network and USB connection events); Future (firewall, application inventory and USB data transfer)**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **AGT-005: Endpoint Resource Monitoring**

**Requirement:**  
The agent shall collect endpoint resource utilization metrics, including CPU, RAM and disk usage, at a configurable interval.

**Acceptance Criteria:**
1. The agent shall collect CPU utilization, memory utilization and disk usage information.
2. The collection interval shall be configurable through the agent policy.
3. The agent shall use a default collection interval when no custom interval is configured.
4. The agent shall transmit collected resource metrics to the backend.
5. The agent shall handle metric collection failures without interrupting security event collection.
6. The agent shall avoid excessive CPU, memory and disk consumption while collecting metrics.

**Priority: P1**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **AGT-006: Agent Registration and Credential Management**

**Requirement:**  
The agent shall register with the backend during its first startup using a valid tenant enrollment token and securely store the Agent ID and agent-specific credentials received from the backend.

**Acceptance Criteria:**
1. The agent shall initiate registration with the backend using the tenant enrollment token.
2. The agent shall receive a unique Agent ID and agent-specific authentication credentials following successful registration.
3. The agent shall store the Agent ID and credentials such that they are not recoverable by non-privileged users.
4. The agent shall use its assigned credentials for subsequent backend authentication.
5. The agent shall not expose enrollment tokens or agent credentials in plaintext logs or configuration files.
6. The agent shall handle registration failures and retry according to a configurable retry policy.
7. The agent shall support credential renewal and re-registration when authorized by the backend.
8. The agent shall stop using credentials that have been revoked by the backend.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **AGT-007: Secure Backend Connectivity**

**Requirement:**  
The agent shall maintain a secure, outbound-initiated connection with the backend to transmit telemetry and receive authorized policy updates.

**Acceptance Criteria:**
1. The agent shall establish a secure, outbound-initiated connection to the backend using TLS.
2. The agent shall authenticate with the backend using its assigned agent credentials.
3. The agent shall send periodic health signals so that connection health is maintained and connection loss is detected.
4. The agent shall detect connection loss and attempt automatic reconnection.
5. Reconnection timing shall be configurable and shall avoid overwhelming the backend.
6. The agent shall resume normal telemetry transmission after successful reconnection.
7. The agent shall validate incoming backend messages before processing them.
8. The agent shall not accept messages from unauthenticated or unauthorized backend connections.
9. For the MVP, the agent shall trust a deployment-provided server certificate, including a self-signed certificate, through configured trust or certificate pinning.
10. The agent shall not disable certificate validation to establish connectivity.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **AGT-008: Event Priority Classification and Transmission**

**Requirement:**  
The agent shall assign each collected event a priority level (P0, P1 or P2) according to the configured collection policy and transmit events based on their assigned priority.

**Acceptance Criteria:**
1. The agent shall support three event priority levels: P0, P1 and P2.
2. The event priority shall be determined by the approved detection content catalog applied through the configured collection policy.
3. P0 events shall be transmitted without waiting for P1 or P2 delivery.
4. P1 events shall be transmitted within 60 seconds of collection at the 99th percentile.
5. P2 events shall be transmitted within 10 minutes of collection at the 99th percentile.
6. The P1 and P2 latency targets shall be configurable within approved bounds.
7. The agent shall preserve event priority during local buffering and subsequent transmission.
8. P0 events shall not be blocked behind bulk P1 or P2 transmission.
9. The agent shall handle transmission failures without silently discarding events.
10. The agent shall support configurable batching for P1 and P2 events.
11. The agent shall support a configurable maximum reporting delay for P1 and P2 events within approved bounds.
12. The agent policy shall identify correlation-critical events that bypass batching and are reported immediately.
13. Correlation-critical events shall be transmitted without waiting for the P1 or P2 batching window.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **AGT-009: Local Event Buffering and Recovery**

**Requirement:**  
The agent shall temporarily store collected events locally when backend connectivity is unavailable and transmit buffered events after connectivity is restored, following the configured priority policy.

**Acceptance Criteria:**
1. The agent shall detect backend connectivity loss.
2. The agent shall continue collecting supported events during temporary connectivity outages.
3. The agent shall store collected events in durable local storage.
4. The agent shall transmit buffered events after backend connectivity is restored.
5. Buffered event priority transmission requirements are defined in AGT-008.
6. The agent shall preserve event identifiers and timestamps during buffering and retransmission.
7. The agent shall buffer up to a default 500 MB or 72 hours of telemetry, whichever is reached first, with capacity configurable between 100 MB and 2 GB.
8. When local storage reaches its configured capacity, the agent shall apply the defined event retention policy and record any dropped events.
9. The agent shall avoid unnecessary duplicate transmission after connectivity is restored.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **AGT-010: Agent Policy Management**

**Requirement:**  
The agent shall receive, validate and apply authorized policy updates from the backend to control its collection and operational behavior.

**Acceptance Criteria:**
1. The agent shall receive policy updates through an authenticated backend connection.
2. The agent shall validate the policy structure and supported policy version before applying an update.
3. The agent shall apply valid policy updates without requiring manual endpoint intervention.
4. The agent shall reject invalid or unsupported policy updates.
5. The agent shall retain the last known valid policy if a new policy fails validation.
6. The agent shall report policy update success or failure to the backend.
7. The agent shall maintain the active policy version for troubleshooting and audit purposes.
8. Policy changes shall not interrupt critical agent operations or cause service instability.

**Priority: P1**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **AGT-011: Remote Agent Command Execution**

**Requirement:**  
The agent shall receive and execute authorized operational commands from the backend and return execution results.

**Acceptance Criteria:**
1. The agent shall accept commands only from an authenticated and authorized backend.
2. The agent shall validate each command against the supported command list before execution.
3. The future release shall support operational commands such as agent health checks, status reporting, diagnostics and policy refresh.
4. The agent shall reject unsupported or unauthorized commands.
5. The agent shall return command execution status and results to the backend.
6. The agent shall record command execution details, including command ID, execution timestamp and outcome.
7. The agent shall prevent duplicate execution of commands where command identifiers and idempotency controls are provided.
8. Autonomous security remediation and unrestricted endpoint command execution shall not be supported.

**Priority: P1**
**Release: Future**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **AGT-012: Agent Service and Installation Protection**

**Requirement:**  
The agent shall protect its service and installed files against unauthorized stopping, modification or removal by non-authorized users.

**Acceptance Criteria:**
1. The agent service shall run with appropriate Windows service permissions.
2. Standard non-administrator users shall not be able to stop or modify the agent service.
3. Standard non-administrator users shall not be able to modify or delete protected agent installation files.
4. Service configuration changes shall require Windows administrator privileges.
5. Authorized administrators shall retain the ability to stop, repair or uninstall the agent.
6. The agent shall report unexpected service termination or detected tampering to the backend when connectivity is available.
7. Protection mechanisms shall not interfere with legitimate Windows administration, operating system updates or authorized agent maintenance.

**Priority: P0**
**Release: Future**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **AGT-013: Local Data Encryption**

**Requirement:**  
The agent shall encrypt sensitive data stored locally to protect endpoint telemetry, configuration and authentication credentials against unauthorized access.

**Acceptance Criteria:**
1. Sensitive locally stored telemetry and configuration data shall be encrypted at rest.
2. Credential and secret protection requirements are defined in AGT-006.
3. Encryption keys shall be protected against unauthorized access and shall not be stored alongside encrypted data in plaintext.
4. The agent shall decrypt stored data only when required for authorized processing or transmission.
5. The agent shall not expose sensitive data, credentials or encryption keys in plaintext logs.
6. The agent shall handle unavailable or corrupted encryption keys securely without exposing protected data.
7. Local data encryption and decryption shall not compromise the integrity of buffered events.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **AGT-014: Adaptive Telemetry Collection and Transmission**
**Requirement:**
The agent shall dynamically adjust telemetry collection, buffering and transmission behavior based on real-time endpoint resource utilization, network connectivity and operational health to maintain effective monitoring while minimizing impact on endpoint performance and network resources.

**Acceptance Criteria:**
1. The agent shall monitor relevant endpoint health metrics, including CPU utilization, memory utilization, disk availability and battery status where applicable.
2. The agent shall monitor network health, including connectivity status, bandwidth availability and transmission failures.
3. The agent shall evaluate endpoint and network health metrics against configurable thresholds.
4. The agent shall dynamically adjust non-critical telemetry collection frequency and transmission intervals based on the evaluated health conditions.
5. Critical event priority requirements are defined in AGT-008.
6. The agent shall reduce or defer non-critical telemetry collection and bulk transmission when endpoint resources or network conditions are constrained.
7. The agent shall restore normal collection and transmission behavior when endpoint and network conditions recover.
8. The agent shall report significant adaptive behavior changes and their reasons to the backend.
9. The agent shall ensure adaptive behavior does not silently discard buffered security events.
10. The agent shall support configurable thresholds and adaptive behavior policies received from the backend.
**Priority: P1**
**Release: MVP (basic resource-aware throttling); Future (advanced adaptive feedback optimization)**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **AGT-015: Collection Continuity**

**Requirement:**  
The agent shall preserve event collection continuity across service restarts, crashes, upgrades and configuration changes.

**Acceptance Criteria:**
1. Duplicate-transmission avoidance requirements are defined in AGT-009.
2. Events that the operating system still retains shall not be silently lost across a service stop or start.
3. The agent shall record and report collection gaps that cannot be recovered.
4. Collection continuity shall survive agent crashes, upgrades and policy changes.
5. The agent shall expose its collection state and last-processed position to authorized operators for troubleshooting.

**Priority: P1**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **AGT-016: Agent Command-Line Lifecycle Management**

**Requirement:**  
The agent shall provide a command-line interface for authorized administrators to install, start, stop, query status of, and remove the agent on supported Windows endpoints during the MVP.

**Acceptance Criteria:**
1. An authorized administrator shall be able to install the agent using the command-line interface.
2. Installation shall require Windows administrator privileges.
3. Installation shall register the agent and its Windows service without requiring an interactive user session.
4. An authorized administrator shall be able to start the agent service using the command-line interface.
5. An authorized administrator shall be able to stop the agent service using the command-line interface.
6. An authorized administrator shall be able to query the installed agent version and service status using the command-line interface.
7. Removal shall require Windows administrator privileges.
8. Removal shall remove agent credentials, buffered telemetry and local configuration.
9. The command-line interface shall reject install, start, stop, status and removal operations from non-authorized users.
10. Installation, start, stop, status query and removal outcomes shall be recorded locally and reported to the backend when connectivity permits.
11. Command-line lifecycle operations shall not require an interactive user session.

**Scope note:** Installer-based installation, upgrade preservation and code-signature verification are provided in a future release under AGT-001.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---