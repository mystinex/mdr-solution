# ADR-0008: WebSocket Console Real-Time Push

Status: APPROVED - ALL PHASES
Date: 2026-11-18
Gate 2 Approval: 2026-11-18
Related Requirements: MDR-015, API-001..API-011, UI-001..UI-010
Related Architecture: `docs/architecture/MDR_End_to_End_Architecture.md`

## Context

The console must receive incident and agent-state changes without manual refresh,
including catch-up after reconnection (`MDR-015`). Push is notification-only; the
UI fetches full details over REST.

## Options Considered

1. **Server-Sent Events (SSE).** Simple unidirectional push with auto-reconnect,
   but limited to HTTP text streams and less flexible for future bidirectional
   features.
2. **WebSocket.** Bidirectional, widely supported, supports heartbeat ping/pong
   and future interactive features; requires explicit reconnect/catch-up logic.
3. **Polling only.** Simple but adds latency and load; fails the real-time
   requirement.

## Decision

Adopt **WebSocket** for console real-time push.

- Authenticate at handshake with short-lived JWT or single-use connection ticket;
  never place long-lived tokens in URLs.
- Bind each socket to verified `tenant_id` and RBAC roles; subscribe only to
  tenant-scoped channels (`tenant:{tenant_id}:ws:incidents`).
- Send lightweight notifications (`event_type`, `tenant_id`, `resource_id`,
  `severity`, `timestamp`, `trace_id`); UI fetches full data via REST.
- Server heartbeat ping/pong and idle timeouts; client exponential-backoff
  reconnect with REST catch-up polling to avoid stale UI.
- WebSocket is never used for endpoint telemetry ingestion.

## Trade-offs

- More client/server logic than SSE (reconnect, catch-up, auth handshake).
- Stateful connections require connection tracking and scale-out fan-out via
  Redis pub/sub.

## Security and Failure Impact

- Tenant-scoped channels prevent cross-tenant leakage.
- Short-lived auth avoids token leakage in logs.
- REST catch-up guarantees eventual consistency after missed socket events.

## Migration Path

The push transport is abstracted in the API layer; SSE or a managed pub/sub
gateway can replace WebSocket without changing notification payload contracts.
