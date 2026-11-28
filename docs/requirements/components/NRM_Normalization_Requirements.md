## 4.3 Event Ingestion and Normalization Requirements

### **NRM-001: Raw Event Preservation**

**Requirement:**  
The system shall preserve the original raw source event payload carried in the Silver transport envelope to maintain event integrity and support future investigation, reprocessing and auditing.

**Acceptance Criteria:**
1. The system shall retain the original raw source event payload received in the Silver transport envelope.
2. The system shall preserve source information, including event provider, event source, event ID and collection metadata where available.
3. The system shall preserve the original event timestamp and collection timestamp.
4. The system shall associate each raw event with its tenant ID, Agent ID and device ID.
5. The system shall prevent unintended modification or loss of the original raw event during subsequent processing.
6. Raw-to-normalized traceability requirements are defined in NRM-007.
7. Raw event retention shall follow the configured data retention policy.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **NRM-002: Structured Event Envelope Generation**

**Requirement:**  
The system shall convert received events into the canonical structured event envelope containing the event payload and required processing metadata.

**Acceptance Criteria:**
1. The system shall convert supported event payloads into the canonical structured envelope defined by the event contract.
2. The envelope shall contain the event identifier, tenant ID, Agent ID and device ID.
3. The envelope shall contain event timestamp, collection timestamp and ingestion timestamp where available.
4. The envelope shall preserve the original event source and provider information.
5. The envelope shall include event priority and relevant collection metadata.
6. The system shall validate the generated envelope against the defined schema.
7. The system shall identify malformed or incomplete events and record the validation failure reason.
8. Raw event reference requirements are defined in NRM-001 and NRM-007.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **NRM-003: OCSF Event Normalization**

**Requirement:**  
The system shall normalize supported structured events into the Open Cybersecurity Schema Framework (OCSF) format and enrich them with relevant device profile and MDR metadata within a standardized MDR event envelope.

**Acceptance Criteria:**
1. The system shall map supported structured events to the appropriate OCSF event classes and attributes.
2. The system shall populate mandatory OCSF attributes required by the applicable event class.
3. The system shall enrich normalized events with relevant device profile information, including device identity and associated tenant context.
4. The system shall include MDR-specific metadata required for downstream detection, correlation, investigation and auditing.
5. The system shall validate normalized events against the selected OCSF schema version.
6. The system shall preserve event identifiers and timestamps across normalization.
7. Traceability requirements are defined in NRM-007.
8. The system shall identify and report normalization failures without silently discarding the original event.
9. OCSF schema version recording requirements are defined in NRM-009.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **NRM-004: Unsupported and Unmapped Event Preservation and Identification**

**Requirement:**  
The system shall identify and preserve events or event attributes that cannot be represented by the selected OCSF schema without losing their original information.

**Acceptance Criteria:**
1. The system shall identify events that cannot be mapped to a supported OCSF event class.
2. The system shall preserve the original raw event payload for unsupported or unmapped events.
3. The system shall retain source-specific attributes that cannot be represented by standard OCSF attributes.
4. The system shall associate unsupported events with their tenant, device and source information.
5. The system shall record the reason an event or attribute could not be mapped.
6. The system shall make preserved unsupported event information available for future normalization improvements and investigation.
7. Unsupported events shall not be silently discarded solely because an OCSF mapping is unavailable.
8. Events explicitly identified as unmapped shall be available to detection where configured to evaluate them.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **NRM-005: Event Schema and Data Validation**

**Requirement:**  
The system shall validate incoming and normalized event data against the applicable event envelope and OCSF schema definitions before making events available for downstream processing.

**Acceptance Criteria:**
1. Incoming event envelope validation requirements are defined in NRM-002.
2. Normalized event validation requirements are defined in NRM-003.
3. The system shall verify the presence and validity of mandatory event attributes.
4. The system shall identify invalid data types, missing required attributes and malformed event structures.
5. The system shall distinguish validation failures from unsupported or unmapped events.
6. The system shall record validation outcomes and failure reasons.
7. Validation failures shall not result in the loss of the original raw event.
8. Valid events shall be made available for downstream detection processing.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **NRM-006: Event Timestamp and Time Standardization**

**Requirement:**  
The system shall maintain consistent event timestamp information and normalize timestamps into UTC for downstream processing, correlation and investigation.

**Acceptance Criteria:**
1. The system shall preserve the original event timestamp and its source timezone or offset when available.
2. The system shall convert valid event timestamps into UTC.
3. The system shall maintain separate timestamps for event occurrence, agent collection and backend ingestion.
4. The system shall identify missing, invalid or potentially inconsistent timestamps.
5. The system shall retain original timestamp information when timestamp conversion or validation fails.
6. The system shall support detection and investigation of potential endpoint clock drift.
7. Timestamp normalization shall not overwrite the original event timestamp.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **NRM-007: Event Normalization Traceability**

**Requirement:**  
The system shall maintain end-to-end traceability across raw event preservation, structured event generation and OCSF normalization to support investigation, auditing and event reprocessing.

**Acceptance Criteria:**
1. The system shall maintain a unique event identifier across all normalization stages.
2. The system shall maintain references linking raw, structured and normalized event representations.
3. The system shall record the normalization outcome and processing timestamps.
4. Schema and mapping version recording requirements are defined in NRM-009.
5. The system shall identify whether an event was successfully normalized, partially normalized, unsupported or rejected.
6. Authorized users and downstream services shall be able to retrieve relevant event representations using the event identifier.
7. The system shall support reprocessing of retained raw events when normalization mappings or schema versions are updated.

**Priority: P1**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **NRM-008: Event Normalization Error Handling**

**Requirement:**  
The system shall handle event normalization and processing failures without silently losing source event information or interrupting the processing of unrelated valid events.

**Acceptance Criteria:**
1. The system shall identify and record normalization failures with the associated event identifier and failure reason.
2. The system shall isolate invalid or failed events from successfully normalized events.
3. A failure in processing one event shall not prevent unrelated valid events from being normalized.
4. The system shall retain failed event information for investigation and potential reprocessing.
5. The system shall support retrying eligible transient normalization failures.
6. The system shall prevent repeated processing failures from causing uncontrolled retry loops.
7. The system shall expose normalization failure information to authorized operational monitoring services.

**Priority: P1**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **NRM-009: OCSF Schema Version Management**

**Requirement:**  
The system shall support version-controlled OCSF schemas to ensure consistent event normalization, validation and backward compatibility as OCSF evolves.

**Acceptance Criteria:**
1. The system shall maintain an explicitly configured OCSF schema version for event normalization.
2. The system shall validate normalized events against the configured OCSF schema version.
3. The system shall associate each normalized event with the OCSF schema version used during normalization.
4. The system shall support controlled schema version upgrades.
5. The system shall validate event mappings and normalization rules for compatibility before activating a new OCSF schema version.
6. The system shall support rollback to a previously approved schema version if an upgrade causes normalization or validation failures.
7. The system shall maintain compatibility between the MDR event envelope and the selected OCSF schema version.
8. The system shall preserve the original raw event so it can be reprocessed using a newer schema version when required.
9. The system shall prevent unsupported or incompatible schema versions from being activated.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **NRM-010: Silver Transport Payload Validation**

**Requirement:**  
The backend shall validate Silver transport payloads produced by the endpoint agent before any Gold normalization, and shall reject or quarantine invalid payloads without losing them.

**Acceptance Criteria:**
1. A Silver payload shall carry the source event payload plus the required identity, timing, provenance, priority, version and idempotency information.
2. The backend shall validate each Silver payload against the approved Silver contract version.
3. Invalid or incomplete payloads shall be recorded with a validation reason and shall not be silently discarded.
4. Valid payloads shall be associated with the correct tenant, agent and device before normalization.
5. Duplicate payloads identified by event identity or idempotency information shall not create duplicate Gold events or detections.
6. Supported Silver contract versions shall be accepted; unsupported versions shall be rejected and recorded.
7. No Gold normalization shall begin before Silver validation succeeds.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---

### **NRM-011: Gold Event Envelope and Immutability**

**Requirement:**  
Normalized Gold OCSF events shall be wrapped in a processing envelope in which the OCSF event is immutable and all downstream processing output is isolated.

**Acceptance Criteria:**
1. The envelope shall contain an immutable OCSF event and a separate mutable processing context.
2. The envelope shall preserve event identity, tenant, agent, device, trace and idempotency information.
3. OCSF schema version and mapping version recording requirements are defined in NRM-009.
4. The system shall reject attempts to mutate a persisted OCSF event.
5. The envelope shall remain traceable to the Silver payload and raw source event.

**Priority: P0**
**Release: MVP**
**Status: APPROVED - ALL PHASES**
**Gate 1 Approval:** 2026-11-18

---