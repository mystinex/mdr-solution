---
name: synthetic-event-generation
description: Rules and patterns for building deterministic synthetic
  Silver/Gold OCSF event generators, attack scenarios, edge cases
  (duplicates, out-of-order, invalid), and repeatable regression fixtures.
---

# Synthetic Event Generation Rules & Guidelines

## 1. Determinism & Seeded Reproducibility
- Every synthetic generator CLI and test factory **must accept an explicit deterministic seed** (e.g., `--seed 42` or `seed=42`) and a base UTC timestamp (`base_time`) so runs produce bit-for-bit identical `event_id`, `trace_id`, timestamps, and payloads across regression runs.
- Never use unseeded `random`, `uuid4()` without a deterministic generator in fixture mode, or `datetime.now()` inside repeatable test fixtures.

## 2. Layer & Schema Alignment
- Support generating payloads at two explicit contract layers defined in `contracts/`:
  1. **Silver JSON Transport (`contracts/silver/`):** Simulates Windows endpoint agent output (Event Log / ETW decoded JSON + host/agent metadata) to test Silver-to-Gold ingestion and OCSF normalization.
  2. **Gold OCSF Wrapper (`contracts/gold/`):** Simulates normalized OCSF events inside the immutable processing envelope to test Event Templates, Pattern Maps/Templates, Correlation Maps/Templates, Risk Scoring, and Incident Builder directly.
- Validate all valid-scenario outputs against `contracts/` JSON Schemas before emitting.

## 3. Required Scenario Catalog
Aligned with the approved DET-010 scenario catalogs under the lowercase `docs/uc/` folder (`DET-010_UC-01..06_scenario_catalog.md`).
Any synthetic event generator or fixture suite must support these six modes:
1. **Valid Baseline OCSF Events:** Benign telemetry across supported OCSF classes (Process `1007`, File `1001`, Registry `201001`, Network `4001`, DNS `4003`, Auth `3002`) matching `EventTemplate` required attributes.
2. **Invalid / Malformed Events:** Missing required fields, wrong data types, invalid OCSF `class_uid`/`type_uid` combinations, missing `tenant_id`, and malformed UTC timestamps to verify boundary rejection and `.dlq` routing.
3. **Single-Event Detection Scenarios:** Targeted events matching a standalone `PatternTemplate` (e.g., suspicious encoded PowerShell execution or LSASS access) that trigger direct detections without correlation.
4. **Multi-Event Correlation Scenarios:** Ordered chains sharing `group_by_keys` (`tenant_id`, `device.uid`, `actor.user.uid`) within `window_seconds` (e.g., phishing process spawn $\rightarrow$ script drop $\rightarrow$ outbound C2 connection) to trigger `CorrelationTemplate` completion.
5. **Out-of-Order & Duplicate Events:**
   - **Duplicates:** Re-emitting identical `(tenant_id, event_id, idempotency_key)` payloads to verify idempotency deduplication.
   - **Out-of-Order & Clock Drift:** Emitting events with skewed `event_time` offsets (within and beyond correlation window tolerance) to verify watermark/window boundary handling.
6. **Repeatable Regression Fixtures:** Export versioned, human-readable JSON fixture bundles under `contracts/fixtures/` or `tests/fixtures/` tagged with `schema_version` and expected pipeline outcomes (expected `event_template_id`, `pattern_matches`, `correlation_id`, `risk_score`, and `origin_type`).

## 4. Safety & Isolation Rules
- Prefix all synthetic tenant and device identifiers clearly (e.g., `tenant_id: "tenant-synth-001"`, `device.uid: "win-synth-host-01"`) so synthetic test traffic can never collide with real tenant data.
- Never embed real malware binaries, live C2 domains, or real credentials in synthetic payloads—use RFC-reserved test domains (`*.example.test`) and benign dummy hashes/commands.
