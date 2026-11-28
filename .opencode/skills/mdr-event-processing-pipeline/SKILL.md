---
name: mdr-event-processing-pipeline
description: Silver-to-Gold processing wrapper layout, Event/Pattern/Correlation
  templates and maps, deterministic Python+JSON risk scoring, non-blocking
  MITRE RAG isolation, and unified Incident Builder inputs.
---

# MDR Event Processing Pipeline Rules & Constraints

## 1. Silver-to-Gold Processing Boundary & Wrapper
- The backend pipeline begins with validated **Silver JSON** payloads emitted by the endpoint agent and normalizes them into **Gold OCSF** before any Event Template or Pattern Template executes.
- Every in-flight Gold event uses a top-level wrapper isolating immutable telemetry from progressive enrichment:
  - `wrapper_version`, `tenant_id`, `agent_id`, `device_id`, `event_id`, `trace_id`, `idempotency_key`
  - `event_time` (endpoint UTC from Silver), `ingest_time` (backend UTC), `processing_timestamps`
  - `source_provenance` (OS family, collector channel/provider, Silver/Bronze traceability ref)
  - `ocsf_event`: Immutable normalized Gold OCSF object (never mutated downstream)
  - `pipeline_context`: Mutable stage outputs (`event_template_id`, `pattern_matches`, `correlation_refs`, `enrichment`, `risk_assessment`)

## 2. Five-Stage Detection & Correlation Separation
Keep these five configuration entities strictly decoupled:
1. **Event Template:** Identifies and validates Gold event types (`ocsf_class_uid`, `activity_ids`, required fields, tags) for both mapped OCSF events and explicitly identified unmapped events. Contains no routing or detection logic.
2. **Pattern Map:** Routing table only—maps an `event_template_id` to one or more `pattern_template_id`s.
3. **Pattern Template:** Evaluates stateless event-level predicates against `ocsf_event`. Emits a direct detection (`emit_direct_detection`), a correlation signal (`emit_correlation_signal`), or both. Must run independently of correlation.
4. **Correlation Map:** Routing table only—maps a `pattern_id` to one or more `correlation_template_id`s.
5. **Correlation Template:** Defines stateful multi-event rules (`group_by_keys`, `window_seconds`, `mode`: `sequence` | `threshold`, `required_patterns`, out-of-order/clock-drift tolerance, and completion policy).

## 3. Non-Blocking MITRE ATT&CK RAG & Non-MITRE Classification
- Runs downstream of detection/correlation as an **optional, failure-tolerant** enrichment step; RAG timeouts, outages, or zero-technique matches must never block detection, risk scoring, or triage routing (see `rag-architecture`, `hybrid-retrieval`, `llm-integration`, and `rag-evaluation`).
- **Non-MITRE Categorization:** Findings without an automated MITRE technique match must carry an explicit `classification_category` (`mitre_attack` vs. non-MITRE labels: `policy_violation`, `health`, `operational`, `anomaly`) so ATT&CK coverage dashboards exclude non-attack noise.
- Structured RAG output must separate:
  - `confirmed_observations`: Direct facts present in `ocsf_event` / evidence
  - `evidence_supported_interpretations`: Inferences backed by retrieved ATT&CK knowledge
  - `hypotheses`: Unconfirmed analytical possibilities
  - `missing_evidence`: Telemetry/artifacts needed to confirm or rule out hypotheses
  - `knowledge_refs` (ATT&CK technique/sub-technique IDs, source citations) and `model_metadata`


## 4. Deterministic Risk Scoring (Python + JSON MVP)
- Implemented in **Python** driven by versioned **JSON rule configurations**.
- Keep three metrics strictly separate:
  1. `detection_confidence` (from Pattern/Correlation evaluation)
  2. `mitre_mapping_confidence` (from RAG retrieval grounding)
  3. `risk_score` & `severity` (deterministic weighted factor calculation)
- Never use an LLM to compute `risk_score`, and never allow ungrounded RAG hypotheses to increase the score. Any bounded MITRE scoring factor must be explicitly configured and explained in `factors: [{ name, weight, value, reason }]`.

## 5. Unified Incident Builder Input & Retroactive Attribution
- Single-event detections and completed multi-event correlations both emit the same `DetectionFinding` contract (`origin_type`: `"single_pattern"` | `"correlated_sequence"`), routed to triage by `risk_score`, `severity`, `asset_criticality`, and environmental context regardless of whether MITRE tags are present.
- Incident Builder consolidates findings into Gold incidents and must never re-run detection, correlation, RAG, or scoring.
- **Analyst Retroactive Tagging:** Incidents must expose an audited `confirmed_mitre_techniques[]` attribute (distinct from automated `rag_suggested_techniques[]`) so analysts can attach confirmed ATT&CK techniques post-triage for accurate threat reporting.
