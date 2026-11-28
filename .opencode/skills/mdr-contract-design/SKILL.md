---
name: mdr-contract-design
description: Canonical schema authoring rules, naming/UTC standards,
  semantic versioning, compatibility gates, and standard error envelopes.
---

# MDR Contract Design Rules & Constraints

## 1. Canonical Source of Truth & Layer Contracts
- Define all platform schemas in `contracts/` (JSON Schema / OpenAPI) as the single source of truth, clearly separated into:
  - **Silver Transport Schemas (`contracts/silver/`):** Agent-decoded JSON payloads + endpoint/agent provenance metadata sent from endpoint agents to backend ingestion (Windows Event Log/ETW for MVP; OS-extensible for Linux/macOS/servers).
  - **Gold Processing & OCSF Schemas (`contracts/gold/`):** Normalized OCSF events wrapped in the immutable processing envelope, plus `DetectionFinding` and Incident models.
  - **Pipeline Config & API Schemas (`contracts/pipeline/`, `contracts/api/`):** Event/Pattern/Correlation templates & maps, REST APIs, stream/DLQ envelopes, and WebSocket events.
- Generate language-specific types (Pydantic models, TypeScript interfaces) from canonical schemas; never hand-edit generated files.


## 2. Naming, Types & Encoding
- **Casing:** Enforce `snake_case` across all event wrappers, OCSF payloads, stream messages, and JSON APIs.
- **Identifiers:** Use explicit string identifiers (`event_id`, `trace_id`, `tenant_id`, `incident_id`, `template_id`).
- **Timestamps:** Use ISO-8601 UTC strings (`YYYY-MM-DDTHH:MM:SS.sssZ`). Always separate `event_time` (endpoint clock) from `ingest_time` (backend clock).
- **Nullability:** Mark every field explicitly as `required` or nullable (`["<type>", "null"]`); avoid ambiguous undefined fields.

## 3. Versioning & Compatibility
- Include `schema_version` (`MAJOR.MINOR.PATCH`) on all wrappers, messages, and templates.
- **Non-Breaking (Minor):** Adding optional fields with defaults or additive enum values.
- **Breaking (Major):** Removing/renaming fields, narrowing types, or changing required rules. Requires explicit approval and a dual-read migration plan.

## 4. Standard Error Envelope
All synchronous APIs and boundary validators must return:
- `error_code`: Machine-readable slug (e.g., `SCHEMA_VALIDATION_FAILED`)
- `message`: Human-readable description
- `trace_id`: Distributed trace ID
- `details`: List of `{ field, reason, rejected_value_summary }`
