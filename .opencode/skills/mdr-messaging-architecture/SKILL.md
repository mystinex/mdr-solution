---
name: mdr-messaging-architecture
description: Broker-agnostic messaging (Redis Streams and Kafka
  portability), idempotency, retries, Dead-Letter Queues (DLQ), and
  WebSocket real-time push rules for the Windows MDR platform.
---

# MDR Messaging & Real-Time Communication Rules

## 1. Broker Abstraction (Redis Streams MVP -> Kafka Scale-Out)
- **Adapter Isolation:** Keep all domain logic independent of Redis
  Streams (`XADD`, `XREADGROUP`, `XACK`) or Kafka (`producer`, `topic`,
  `offset`) primitives behind a clean `EventBus` / `MessageBroker`
  interface.
- **Standard Transport Envelope:** Every async message must use a
  broker-agnostic envelope:
  - `message_id`: Unique broker publication ID
  - `idempotency_key`: Deterministic business key (`{tenant_id}:{event_id}:{stage}:{rule_version}`)
  - `tenant_id`: Mandatory tenant isolation scope
  - `trace_id`: Distributed W3C trace correlation ID
  - `partition_key`: Entity ordering key (`{tenant_id}:{device_uid}` for telemetry, `{tenant_id}:{correlation_key}` for correlation)
  - `published_at`: UTC ISO-8601 timestamp
  - `schema_version`: Payload schema version
  - `attempt`: Integer delivery counter (starts at `1`)
  - `payload`: Typed domain payload
- **Redis Streams MVP Rules:**
  - Use explicit consumer groups per service (`cg.<service_name>`),
    bounded stream trimming (`MAXLEN ~`), and `XAUTOCLAIM` recovery
    for stalled/crashed consumers.
- **Kafka Migration Readiness:**
  - Map logical stream names 1:1 to topic names, map `partition_key` to
    Kafka message key for partition ordering, and avoid relying on
    Redis-specific stream IDs (`<ms>-<seq>`) for business timestamps or
    ordering.

## 2. At-Least-Once Delivery, Retries & DLQ
- **Idempotency & Ack Ordering:** Check idempotency state before
  committing side effects and acknowledge (`XACK` / offset commit) only
  after durable DB persistence or downstream publication succeeds.
- **Failure Classification:**
  - **Transient errors** (network/DB timeouts): Retry with exponential
    backoff + jitter up to `max_attempts`.
  - **Permanent errors** (schema validation failure, corrupt payload):
    Route immediately to DLQ without retrying.
- **Dead-Letter Queue (`<stream_name>.dlq`):**
  - Publish failed messages with `dlq_id`, `failed_at` (UTC),
    `source_stream`, `consumer_group`, `failure_category`, `error_code`,
    `error_message`, and `original_envelope`.

## 3. Real-Time Analyst Console Push (WebSockets)
- **Use Case Boundary:** Use WebSockets (or SSE) strictly for pushing
  real-time notifications (new high-severity incidents, incident status
  changes, pipeline health alerts) to connected analyst UI sessions.
  Never use WebSockets for endpoint telemetry ingestion.
- **Authentication & Tenant Isolation:**
  - Authenticate WebSocket connections during handshake using short-lived
    JWTs or single-use connection tickets (never pass long-lived tokens
    in URL query logs).
  - Bind each connection to authenticated `tenant_id` and RBAC roles;
    subscribe sockets strictly to tenant-scoped pub/sub channels
    (`tenant:{tenant_id}:ws:incidents`).
- **Payload & Resilience Rules:**
  - Send lightweight event notifications (`event_type`, `tenant_id`,
    `resource_id`, `severity`, `timestamp`, `trace_id`) matching
    `mdr-contract` schemas; let the UI fetch full incident details via
    REST API if needed.
  - Implement server heartbeat `ping/pong` intervals, idle timeouts, and
    client exponential-backoff reconnect with REST catch-up polling so
    missed socket events during brief disconnects never cause stale UI
    state.
