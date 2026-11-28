## 4.2 Backend Gateway and Agent Management Requirements

### **BKD-001: Agent Connection and Initial Registration**

**Requirement:**  
The backend shall accept incoming agent connections and validate the tenant enrollment token during the agent's initial registration.

**Acceptance Criteria:**
1. The backend shall accept authenticated agent registration requests over a secure connection.
2. The backend shall validate the tenant enrollment token before registering an agent.
3. The backend shall reject invalid, expired, revoked or previously consumed enrollment tokens.
4. The backend shall associate successfully registered agents with the correct tenant in accordance with BKD-004.
5. The backend shall return registration success or failure with an appropriate response.
6. The backend shall prevent unauthorized agents from registering or accessing tenant resources.
7. The backend shall record agent registration details, including tenant ID, registration timestamp and registration outcome.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **BKD-002: Agent Identity and Authentication**

**Requirement:**  
The backend shall generate a unique Agent ID and agent-specific authentication credentials for each successfully registered agent and use them to authenticate subsequent agent connections.

**Acceptance Criteria:**
1. The backend shall generate a unique Agent ID for each successfully registered agent.
2. The backend shall generate agent-specific authentication credentials.
3. The backend shall securely store agent credential information and associate it with the correct tenant and Agent ID.
4. The backend shall validate agent credentials during subsequent connections.
5. The backend shall reject connections using invalid, expired or revoked credentials.
6. The backend shall support credential renewal and revocation.
7. The backend shall prevent credentials belonging to one agent or tenant from being used to authenticate another agent.
8. The backend shall record credential issuance, renewal and revocation activities for auditing.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **BKD-003: Device Profile Management**

**Requirement:**  
The backend shall maintain a device profile for each registered endpoint and update the profile when device attributes change.

**Acceptance Criteria:**
1. The backend shall create a device profile when an agent completes initial registration.
2. The backend shall associate each device profile with its Agent ID and tenant ID.
3. The backend shall store device attributes received from the agent, including hostname, IP address, MAC address, operating system and hardware information.
4. The backend shall update the existing device profile when device attributes change.
5. The backend shall avoid creating duplicate device profiles for the same registered device during normal agent reconnection or service restart.
6. The backend shall maintain device profile creation and last-updated timestamps.
7. The backend shall support device re-registration and identity reconciliation when an agent is reinstalled or its credentials are renewed.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **BKD-004: Tenant Data Isolation**

**Requirement:**  
The backend shall logically isolate each tenant's agents, device profiles, telemetry, configurations and operational data to prevent unauthorized cross-tenant access.

**Acceptance Criteria:**
1. The backend shall associate every registered agent and received event with a valid tenant ID.
2. The backend shall enforce tenant isolation when processing agent connections and requests.
3. The backend shall prevent agents belonging to one tenant from accessing another tenant's data.
4. The backend shall enforce tenant isolation across device profiles, event processing and persistent storage.
5. The backend shall validate tenant ownership before processing policy updates.
6. The backend shall ensure tenant-scoped APIs return only authorized tenant data.
7. Unauthorized cross-tenant access attempts shall be rejected and recorded for auditing.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **BKD-005: Event Ingestion and Detection Pipeline Integration**

**Requirement:**  
The backend shall receive, validate and reliably deliver telemetry events to the detection pipeline for further processing.

**Acceptance Criteria:**
1. The backend shall accept telemetry events from authenticated agents.
2. The backend shall validate event structure, Agent ID, tenant ID and required metadata.
3. The backend shall preserve event identifiers, timestamps, priority and source information.
4. The backend shall associate events with the correct tenant and device.
5. The backend shall ensure accepted events are made available to the detection pipeline for processing.
6. The backend shall support reliable delivery, retry and recovery during temporary processing failures.
7. The backend shall prevent duplicate processing from producing duplicate detection outcomes.
8. Silver payload validation requirements are defined in NRM-010.
9. Invalid or unsupported payload quarantine requirements are defined in NRM-010.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **BKD-006: Agent Connection Status and Health Monitoring**

**Requirement:**  
The backend shall monitor and maintain the connection status and operational health of each registered agent.

**Acceptance Criteria:**
1. The backend shall maintain the connection status of each registered agent.
2. The backend shall identify agents as Online, Offline or Stale based on connection and heartbeat information.
3. The backend shall update the agent's last-seen timestamp when valid communication is received.
4. The backend shall detect unexpected connection loss or missed keep-alive messages.
5. The backend shall update the agent status when a connection is established, lost or restored.
6. The backend shall expose agent connection status and last-seen information to authorized console users.
7. The backend shall retain the last known agent status and relevant status transition timestamps.
8. The backend shall distinguish connectivity status from agent operational health where health information is available.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **BKD-007: Agent Policy Distribution**

**Requirement:**  
The backend shall securely distribute authorized policy updates to registered agents.

**Acceptance Criteria:**
1. The backend shall support sending authorized policy updates to registered agents.
2. The backend shall validate the target Agent ID and tenant ownership before dispatching a policy update.
3. The backend shall authenticate and authorize policy distribution requests.
4. The backend shall track policy versions and identify the active policy version assigned to each agent.
5. The backend shall retry policy delivery when an agent is temporarily disconnected, subject to policy validity and expiration.
6. The backend shall reject expired, unauthorized or unsupported policy updates.
7. The backend shall record policy distribution activities, including requester, target agent, timestamp and outcome.
8. For the MVP, policy updates shall be the only backend-initiated agent operational action; other agent commands are deferred.
9. For the MVP, the backend shall load initial policy from a default deployment location into its policy store before distribution.

**Priority: P1**
**Release: MVP (policy distribution)**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **BKD-008: Agent Lifecycle Management**

**Requirement:**  
The backend shall maintain the lifecycle of registered agents, including registration, activation, status changes, credential revocation and decommissioning.

**Acceptance Criteria:**
1. The backend shall maintain the registration and operational state of each agent.
2. The backend shall support agent activation and deactivation by authorized administrators.
3. Credential revocation for decommissioned or compromised agents shall follow BKD-002.
4. The backend shall prevent deactivated or decommissioned agents from establishing authenticated connections.
5. The backend shall retain relevant agent registration and decommissioning history for audit purposes.
6. The backend shall distinguish an offline agent from a deactivated or decommissioned agent.
7. The backend shall support agent re-enrollment through an authorized registration process.

**Priority: P1**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **BKD-009: Agent Communication and Message Delivery Management**

**Requirement:**  
The backend shall support secure, persistent communication with registered agents for telemetry ingestion and policy distribution.

**Acceptance Criteria:**
1. The backend shall establish authenticated communication sessions with registered agents.
2. The backend shall support bidirectional communication between the backend and connected agents.
3. The backend shall detect interrupted communication sessions.
4. The backend shall support reconnection and recovery following temporary network failures.
5. The backend shall track message delivery and execution status where supported.
6. The backend shall support concurrent communication with multiple registered agents.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **BKD-010: Backend and Agent Operational Health**

**Requirement:**  
The backend shall monitor the operational health of agent communication and event ingestion services to identify failures and processing interruptions.

**Acceptance Criteria:**
1. The backend shall monitor agent connection service health.
2. The backend shall monitor the availability and delivery health of the event processing pipeline.
3. The backend shall identify ingestion failures, processing pipeline failures and abnormal processing delays.
4. The backend shall expose relevant operational health information to authorized administrators.
5. The backend shall record service failures and recovery events with timestamps.
6. The backend shall support recovery of pending event messages following temporary backend service restarts.

**Priority: P1**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **BKD-011: Agent Operational Command Execution**

**Requirement:**  
The backend shall securely distribute and track authorized operational commands to registered agents in a future release.

**Acceptance Criteria:**
1. The backend shall support sending authorized operational commands to registered agents.
2. The backend shall validate the target Agent ID and tenant ownership before dispatching a command.
3. The backend shall authenticate and authorize command dispatch requests.
4. The future release shall support operational commands such as health checks, status requests, diagnostics and policy refresh.
5. The backend shall assign a unique command identifier to each dispatched command.
6. The backend shall track command delivery and execution status, including pending, delivered, completed and failed.
7. The backend shall retry delivery when an agent is temporarily disconnected, subject to command validity and expiration.
8. The backend shall reject expired, unauthorized or unsupported commands.
9. The backend shall record command distribution and execution activities, including requester, target agent, timestamp and outcome.
10. Autonomous endpoint security remediation commands shall not be supported.

**Priority: P1**
**Release: Future**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18