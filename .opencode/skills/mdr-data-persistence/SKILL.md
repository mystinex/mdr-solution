---
name: mdr-data-persistence
description: PostgreSQL schema design, migrations, multi-tenant data
  isolation, indexing, and Redis cache/state-window patterns for the
  Windows MDR platform.
---

# MDR Data & Persistence Rules (PostgreSQL & Redis)

## 1. Storage Responsibility Split
- **Bronze / Silver Archival Storage (Object / Blob / Append Store):**
  - Retains raw/Silver ingestion payloads referenced by `raw_ref` / `provenance_ref` for forensic auditability and OCSF reprocessing without bloating operational relational tables.
- **PostgreSQL (Gold Durable System of Record):**
  - Stores Gold normalized OCSF events (or indexed event summaries), `DetectionFinding` records, Incidents, Investigation timelines, Configuration Templates/Maps (`EventTemplate`, `PatternMap`, `PatternTemplate`, `CorrelationMap`, `CorrelationTemplate`), and immutable security audit logs.
  - Use `JSONB` columns for flexible OCSF attributes, `unmapped` fields, and deterministic risk factor breakdowns while keeping query/filter keys (`tenant_id`, `os_type`, `event_id`, `device_uid`, `class_uid`, `event_time`, `status`, `severity`) as typed, indexed columns.
- **Redis (Ephemeral State, Cache & MVP Streams):**
  - Stores stateful correlation windows, idempotency deduplication keys, hot config/template caches, rate-limit counters, and MVP Redis Streams.
  - Never treat Redis as the sole durable store for incidents, audit records, or archived Silver/Bronze telemetry.


## 2. PostgreSQL Schema, Migrations & Query Rules
- **Multi-Tenant Isolation:**
  - Every tenant-scoped table must include `tenant_id NOT NULL` as the
    leading column in composite primary keys and composite indexes
    (e.g., `(tenant_id, event_time DESC)`, `(tenant_id, status,
    created_at DESC)`).
  - Enforce parameterized queries exclusively (`$1`, `:param`); never
    concatenate or interpolate untrusted telemetry into SQL strings.
- **Timestamps & Immutability:**
  - Use `TIMESTAMPTZ` (stored in UTC) for all timestamp columns
    (`event_time`, `ingest_time`, `created_at`, `updated_at`).
  - Never issue `UPDATE` or `DELETE` statements against immutable
    security audit log tables or normalized OCSF event columns.
- **Migrations:**
  - Manage all DDL changes via versioned, forward-only migration files
    (e.g., Alembic / node-pg-migrate / SQL migrations) committed in the
    repo. Never rely on auto-create DDL in production startup.
- **Connection Pooling:**
  - Use bounded async connection pools with explicit statement and
    connect timeouts.

## 3. Redis Key Naming, TTL & Concurrency Rules
- **Canonical Key Namespace:**
  - Prefix every key with tenant and domain scope:
    - Idempotency: `tenant:{tenant_id}:idem:{stage}:{idempotency_key}`
    - Correlation window: `tenant:{tenant_id}:corr:{correlation_id}:{group_key}`
    - Config cache: `tenant:{tenant_id}:cfg:{resource}:{version}`
- **Mandatory TTLs:**
  - Every non-stream Redis key **must** set an explicit `TTL` (`EX` /
    `PX`) aligned with the correlation window + clock-drift buffer or
    idempotency retention window to prevent unbounded memory growth.
- **Atomic State Updates:**
  - Use Redis `SET NX EX` for atomic idempotency claims, and Lua
    scripts or `MULTI/EXEC` pipelines for atomic correlation window
    threshold/sequence checks so concurrent workers cannot double-fire
    a single correlation completion.
