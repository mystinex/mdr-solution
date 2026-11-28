---
name: endpoint-buffering-transport
description: Bounded local disk/memory telemetry buffering, batching,
  idempotency, retry backoff, and agent-to-backend Silver JSON transport.
---

# Endpoint Buffering & Silver JSON Transport Rules

## 1. Bounded Local Buffering & Backpressure
- **Two-Tier Queue:** Use a small bounded in-memory ring/channel for hot batching backed by an append-only, crash-safe **local disk spool** (e.g., segmented WAL / SQLite WAL / memory-mapped queue) so telemetry survives network outages and agent restarts.
- **Hard Resource Caps:**
  - Enforce configurable max memory queue size (e.g., <= 64 MB) and max disk spool quota (e.g., <= 512 MB–1 GB).
  - When the disk spool hits capacity, apply explicit overflow policy (`drop_oldest` or `drop_low_priority` while preserving high-priority process/auth events) and increment dropped-event telemetry counters—never fill the endpoint's `C:\` drive.
- **Ack-Before-Delete:** Advance the disk spool read offset / delete acknowledged segments **only** after the backend ingestion endpoint returns HTTP `200`/`202` (or confirmed stream ack).

## 2. Batching, Compression & Silver JSON Transport
- Send Silver JSON events in compressed batches (`gzip` or `zstd` with `Content-Encoding`) bounded by both max event count (e.g., 100–500 events) and max flush interval (e.g., 1–5 seconds) for low-latency detection.
- Include batch-level `batch_id`, `tenant_id`, `agent_id`, `schema_version`, and per-event `idempotency_key` (`{tenant_id}:{agent_id}:{event_id}`) so backend retries never create duplicate Gold events.
- Retry transient failures (`429`, `502`, `503`, `504`, network timeouts) with **exponential backoff + full jitter** and respect `Retry-After` headers; quarantine or drop permanent `400` schema rejections after logging diagnostic counters without blocking the rest of the queue.
