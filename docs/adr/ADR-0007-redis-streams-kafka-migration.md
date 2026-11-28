# ADR-0007: Redis Streams MVP with Kafka Migration Thresholds

Status: APPROVED - ALL PHASES
Date: 2026-11-18
Gate 2 Approval: 2026-11-18
Related Requirements: BKD-005, BKD-009, BKD-010, MDR-013, NFR REL/OBS
Related Architecture: `docs/architecture/MDR_End_to_End_Architecture.md`

## Context

The MVP targets 100 endpoints on a single host and must stay operationally lean,
while Phase 2+ targets 1,000 then 10,000+ endpoints with horizontal scaling. The
platform requires at-least-once delivery, consumer groups, recovery of stalled
messages and DLQs, behind a broker-agnostic abstraction.

## Options Considered

1. **Kafka from day one.** Strong durability and scale, but heavy operational
   footprint for a 100-endpoint single-host MVP.
2. **Redis Streams for the MVP with a broker-agnostic abstraction.** Uses the
   already-required Redis, supports consumer groups, `XAUTOCLAIM` and trimming,
   and maps cleanly to Kafka later.
3. **Database-backed queue only.** Simplest, but lacks efficient fan-out and
   consumer-group semantics at scale.

## Decision

Adopt option 2: **Redis Streams in the MVP** behind an `EventBus`/`MessageBroker`
interface, with **Kafka/Azure Event Hubs** as the Phase 2+ target.

Migration triggers (any sustained):
- More than ~2,000 events/sec ingestion, or more than ~500 active endpoints.
- Need for cross-region replication, long retention replay, or multi-broker HA.
- Consumer lag on Redis becomes an operational bottleneck.

Logical stream names map 1:1 to Kafka topics; `partition_key` maps to the Kafka
message key; Redis-specific stream IDs are never used as business timestamps or
ordering.

## Trade-offs

- Redis Streams has weaker durability/replay guarantees than Kafka; acceptable at
  MVP scale with PostgreSQL as the durable system of record.
- A migration project is deferred but bounded by the abstraction and naming
  conventions.

## Security and Failure Impact

- Every message carries `tenant_id` and `trace_id`; consumers enforce tenant
  scope.
- Ack only after durable persistence/publication; `XAUTOCLAIM` recovers stalled
  messages; permanent failures route to `<stream>.dlq`.

## Migration Path

Implement Kafka adapters against the same interface, keep envelope and stream
naming stable, and cut over per stream with dual-write or replay as needed.
