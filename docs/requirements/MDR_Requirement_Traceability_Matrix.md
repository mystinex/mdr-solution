# MDR Requirement Traceability Matrix

Version: 0.3
Status: APPROVED - ALL PHASES
Gate 1 Approval: 2026-11-18
Last Reviewed: 2026-11-28
Scope: Windows MVP with production-scope rows marked.

This matrix links product requirements to component requirement IDs and MVP use cases.
It is a Gate-1 artifact; it does not replace the component documents.

**Priority rule:** a P0 product requirement is gated only by its P0 component requirements.
P1 component requirements listed alongside it are MVP-scope supporting requirements and must
not be required for that product requirement's acceptance.

## 1. Product Requirement to Component Requirements

| Product | Title | Release | Component requirements |
| :--- | :--- | :--- | :--- |
| MDR-001 | Endpoint Monitoring and Telemetry Collection | MVP | AGT-002, AGT-003, AGT-004, AGT-005, AGT-006, AGT-007, AGT-008, AGT-009, AGT-010, AGT-013, AGT-014, AGT-015, AGT-016; BKD-003, BKD-004, BKD-005; NRM-001, NRM-002 |
| MDR-002 | Event Ingestion and Normalization | MVP | BKD-001, BKD-002, BKD-004, BKD-005; NRM-003, NRM-004, NRM-005, NRM-006, NRM-007, NRM-008, NRM-009, NRM-010, NRM-011 |
| MDR-003 | Security Threat Detection | MVP | NRM-002, NRM-004, NRM-011; DET-001, DET-002, DET-003, DET-004, DET-005, DET-006, DET-007, DET-008, DET-009, DET-010 |
| MDR-004 | Multi-Event Correlation | MVP | DET-003, DET-007, DET-008, DET-009; COR-001, COR-002, COR-003, COR-004, COR-005, COR-006 |
| MDR-005 | Risk Assessment and Prioritization | MVP | DET-005, DET-009; COR-004, COR-006; RSK-001, RSK-002, RSK-003, RSK-004, RSK-005, RSK-006 |
| MDR-006 | Threat Intelligence and Explanation | MVP | DET-005; MIT-001, MIT-002, MIT-003, MIT-004, MIT-005, MIT-007 |
| MDR-007 | Incident Generation and Investigation | MVP | DET-005, DET-009; COR-004, COR-006; RSK-001, RSK-003, RSK-004, RSK-006; MIT-004, MIT-005; INC-001, INC-002, INC-003, INC-004, INC-008, INC-009 |
| MDR-008 | Security Notifications | MVP | INC-001, INC-008; NTF-001, NTF-003, NTF-004, NTF-005, NTF-006 |
| MDR-009 | Analyst Visibility and Administration | MVP | BKD-006, BKD-008; INC-002, INC-003, INC-004; UI-001, UI-002, UI-003, UI-004, UI-007; API-001, API-002, API-004 |
| MDR-010 | Platform API | MVP | API-001, API-002, API-003, API-004, API-006; UI-001, UI-004; PRF-003. Supporting: API-007, API-008, API-009 |
| MDR-011 | Tenant, Identity and Access Management | MVP | IAM-001, IAM-002, IAM-003, IAM-004, IAM-005, IAM-006, IAM-008; BKD-009; UI-001 |
| MDR-012 | Data Lifecycle, Retention and Privacy | MVP | DAT-001, DAT-002, DAT-003, DAT-004, DAT-005, DAT-007; NRM-001; INC-002; AVL-002 |
| MDR-013 | Operational Observability and Event Replay | MVP | OBS-001, OBS-002, OBS-003, OBS-004; REL-006, REL-007; BKD-010 |
| MDR-014 | Evidence-Grounded AI Governance | MVP | MIT-004, MIT-005, MIT-006, MIT-007; RSK-004 |
| MDR-015 | Real-Time Console Updates | MVP | API-005; UI-001, UI-002; OBS-001 |

## 2. MVP Use Case to Component Requirements

| Use case | Title | Product | Component requirements |
| :--- | :--- | :--- | :--- |
| UC-01 | Malware Detection and Remediation Monitoring | MDR-003, MDR-005, MDR-007 | AGT-008; BKD-005; NRM-003, NRM-010, NRM-011; DET-006, DET-007, DET-008, DET-009, DET-010; RSK-001, RSK-004, RSK-005; INC-001, INC-002, INC-008; NTF-001, NTF-003, NTF-005 |
| UC-02 | Suspicious Login and Privilege Activity Detection | MDR-003, MDR-004, MDR-005, MDR-007 | AGT-007; NRM-006; DET-002, DET-003, DET-007, DET-008, DET-009, DET-010; COR-001, COR-002, COR-003, COR-004, COR-005, COR-006; RSK-001, RSK-004, RSK-005; INC-001, INC-008 |
| UC-03 | Account and Security Group Change Detection | MDR-003, MDR-005, MDR-007 | AGT-007; NRM-006; DET-006, DET-007, DET-008, DET-009, DET-010; RSK-001, RSK-004; INC-001, INC-008; MIT-001, MIT-004, MIT-005 |
| UC-04 | Persistence Mechanism Detection | MDR-003, MDR-004, MDR-005, MDR-007 | AGT-004, AGT-008; NRM-006; DET-006, DET-007, DET-008, DET-009, DET-010; COR-001, COR-006; RSK-001, RSK-004; INC-001, INC-008 |
| UC-05 | Windows Defender Protection Change Detection | MDR-003, MDR-004, MDR-005, MDR-007 | AGT-008; NRM-006; DET-006, DET-007, DET-008, DET-009, DET-010; COR-001, COR-006; RSK-001, RSK-004; INC-001, INC-008 |
| UC-06 | Windows Security Log Tampering Detection | MDR-003, MDR-005, MDR-007, MDR-008 | AGT-009; NRM-004, NRM-006; DET-006, DET-007, DET-008, DET-009, DET-010; RSK-001, RSK-004; INC-001, INC-008; NTF-001, NTF-005 |
| UC-07 | Unsigned or Untrusted Application Installation Detection | MDR-001, MDR-003, MDR-007, MDR-008 | Future: AGT-004 extension, DET-010 extension, INC-008, NTF-001 |
| UC-08 | USB Device Connection Visibility | MDR-001, MDR-009 | AGT-004 (connection activity), NRM-003, UI-001 |
| UC-09 | USB Data Transfer Detection | MDR-001, MDR-003, MDR-007, MDR-008 | Future: AGT-004 extension, DET-010 extension, INC-001, NTF-001 |

## 3. Non-Functional Verification Mapping

| NFR group | IDs | Verification approach |
| :--- | :--- | :--- |
| Performance and scale | PRF-001 to PRF-006 | Load test at MVP scale; latency measurement at defined percentiles; endpoint resource measurement |
| Scalability | SCL-001, SCL-002 | Scale test to MVP device ceiling; documented ceiling and expansion path |
| Reliability | REL-001 to REL-007 | Fault injection: broker/DB/LLM outage, restart, duplicate delivery, DLQ replay, idempotent reprocessing |
| Security | SEC-001 to SEC-008 | Auth bypass, cross-tenant access, injection, secret handling, credential storage and XSS review |
| Availability and recovery | AVL-001 to AVL-003 | Failover test, restore test, RPO/RTO evidence |
| Auditability | AUD-001, AUD-002 | Audit completeness and immutability verification |
| Maintainability | MNT-001 to MNT-003 | Content-change-without-code test, deployment rollback, config validation |
| Cost | CST-001 | Metered-cost report for MVP steady state |
| Observability | OBS-001, OBS-002, OBS-003 | Log/metric/trace presence, alert firing, audit-versus-telemetry separation checks |

## 4. Gate-1 Dependencies and Resolution Status

| Item | Owner | Status |
| :--- | :--- | :--- |
| Gate-1 approval of this requirement set | Product owner / approvers | Approved 2026-11-18 |
| MVP detection scenario catalog populated and validated (DET-010) | Detection content owner | Approved 2026-11-28 (`docs/uc/` catalogs) |
| Silver and Gold contract details and version identifiers | Contract gate | Approved 2026-11-28 (Gate 3) |
| Role catalogue (glossary) approved | Security Lead | Approved 2026-11-28 (`docs/requirements/MDR_Glossary.md`) |
| Numeric NFR baseline (latency, RPO/RTO, retention, cost, quotas) approved | Product Owner / Engineering Lead | Approved 2026-11-18 (`MDR_NFR_Requirements.md`) |
| UI requirement additions UI-006 to UI-008 reviewed | Frontend owner | Resolved in baseline 0.2 |
| Production-scope items kept out of MVP acceptance | Product owner | Resolved in baseline 0.2 |
