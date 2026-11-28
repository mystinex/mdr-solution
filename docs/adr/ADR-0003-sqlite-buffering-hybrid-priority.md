# ADR-0003: SQLite Buffering with Hybrid Priority Scheduling

Status: APPROVED - ALL PHASES
Date: 2026-11-18
Gate 2 Approval: 2026-11-18
Related Requirements: AGT-008, AGT-009, AGT-013, AGT-014, AGT-015
Related Architecture: `docs/architecture/AGT_Windows_Endpoint_Agent_Architecture.md`

## Context

The agent must durably buffer telemetry during outages, preserve priority
(P0/P1/P2) across buffering and retransmission, avoid starving P0 behind bulk
P1/P2 traffic, encrypt data at rest, and bound storage (`AGT-008`, `AGT-009`).
It must also avoid unnecessary duplicate transmission and survive crashes and
restarts (`AGT-015`).

## Options Considered

1. **Append-only segmented log files.** Simple writes and good throughput, but
   querying by priority/ack state and implementing retention is custom and
   error-prone.
2. **In-memory queues with periodic flush.** Low latency but risks data loss on
   crash and complicates durability guarantees.
3. **SQLite with a hybrid priority scheduler.** Durable, transactional storage
   with indexed priority queries, combined with in-memory wakeup signals and an
   event-driven scheduler.

## Decision

Adopt option 3.

- **Storage:** a single SQLite `events` table with a `priority` column and
  partial indexes, in WAL mode. Splitting into per-priority tables is a
  supported future optimization if contention requires it.
- **Wakeup signals:** separate in-memory `tokio::sync::Notify` handles per
  priority so a P0 arrival immediately wakes the P0 sender.
- **Scheduler:** event-driven; it computes the next P1/P2 deadline and uses
  `sleep_until`. There is no busy polling; P0 bypasses waiting.
- **Encryption:** sensitive payload columns/blobs are encrypted with
  AES-256-GCM; the data key is protected by Windows DPAPI/CNG and the database
  file is ACL-protected.
- **Bounds and retention:** 500 MB or 72 hours default (100 MB–2 GB
  configurable); eviction follows policy and dropped events are recorded.
- **Delivery semantics:** only acknowledged payloads are evicted; retries reuse
  idempotency keys.

## Trade-offs

- SQLite adds I/O overhead versus an in-memory queue, but provides durability
  and simple recovery.
- A single table can contend under very high throughput; per-priority tables are
  an available mitigation.
- Encryption of columns complicates some queries; priority/status indexes remain
  on non-sensitive columns.

## Security and Failure Impact

- Encryption at rest and ACLs protect telemetry and secrets from non-privileged
  users.
- WAL mode and transactional writes support crash recovery without corrupting
  the buffer.
- P0 starvation is prevented by independent wakeups and scheduler priority.
- Silent discard is prohibited; retention drops are recorded and reported.

## Migration Path

Buffering sits behind a repository trait. SQLite can be replaced by another
embedded store in Phase 2+ without changing Silver enrichment or the transport
client. Per-priority table partitioning can be introduced without a schema break
for callers.
