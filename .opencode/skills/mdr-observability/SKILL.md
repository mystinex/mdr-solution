---
name: mdr-observability
description: Structured JSON logging, OpenTelemetry trace propagation,
  Prometheus/OTel metrics, and separation of operational telemetry from
  security audit logs.
---

# MDR Observability Rules & Constraints

## 1. Operational Telemetry vs. Security Audit Separation
- Keep operational observability (application logs, metrics, spans) strictly separate from durable security/audit records (Bronze telemetry, Gold incidents, compliance audit logs).
- Never rely on operational log retention for security compliance or forensic evidence.

## 2. Structured Logging Rules
- Emit single-line JSON logs to `stdout` in all backend services.
- Include standard correlation fields on every log entry: `timestamp` (UTC ISO-8601), `level`, `service`, `env`, `tenant_id`, `trace_id`, and `event_id` (when processing an event).
- Redact high-sensitivity telemetry fields (e.g., command-line secrets, tokens) from operational application logs.

## 3. Distributed Tracing & Metrics
- Propagate W3C `traceparent` / `trace_id` across HTTP headers and async stream message envelopes from ingestion through Incident Builder.
- Expose `/healthz` (liveness), `/readyz` (dependency readiness), and `/metrics` endpoints tracking:
  - Stage throughput, processing latency histograms, consumer lag, retry counts, DLQ rates, and active correlation window counts.
