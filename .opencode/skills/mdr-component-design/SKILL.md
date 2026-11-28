---
name: mdr-component-design
description: Component ownership boundaries, Silver-to-Gold handoff seams,
  stateless vs. stateful service rules, and failure isolation.
---

# MDR Component Design Rules & Constraints

## 1. Core Component Boundaries
- **Endpoint Agent (Windows MVP; Linux/macOS/Server Extensible):** Captures raw OS telemetry (**Bronze**), decodes and enriches it with agent/host/tenant metadata into **Silver JSON**, buffers locally, and forwards securely to the backend.
- **Ingestion & Normalization Service:** Authenticates incoming Silver JSON payloads, validates Silver schemas, archives provenance/traceability records, normalizes events into **Gold OCSF**, and wraps them in the immutable processing envelope before detection begins. Contains zero detection logic.
- **Event Router & Validator:** Matches Gold events against `EventTemplate` definitions (including explicitly identified unmapped events) and routes via `PatternMap`.
- **Pattern Engine:** Evaluates stateless single-event `PatternTemplate` rules against Gold `ocsf_event`. Emits direct `DetectionFinding` events and/or correlation signals.
- **Correlation Engine:** Maintains stateful sliding/tumbling time windows in Redis per `CorrelationTemplate` and `group_by_keys`. Emits `DetectionFinding` when thresholds/sequences complete.
- **MITRE RAG & Risk Scorer:** Appends non-blocking MITRE ATT&CK/RAG context (separating confirmed observations from hypotheses) and computes deterministic Python+JSON risk scores.
- **Incident Builder:** Consolidates `DetectionFinding` records into Gold incidents and publishes real-time notifications.

## 2. Dependency & Coupling Rules
- Services communicate asynchronously via broker streams for telemetry processing and synchronously via typed REST APIs for analyst UI queries and control-plane config reads.
- Keep backend detection, correlation, scoring, and incident engines OS-agnostic (operating on Gold OCSF attributes) so adding Linux/macOS or server agents requires only new collectors and Silver-to-Gold normalizers.
- Depend on abstract repository/broker interfaces inside domain modules; isolate Redis, PostgreSQL, HTTP, and LLM/RAG SDKs inside adapter layers.
