# ADR-0002: WebSocket (WSS) Agent Transport

Status: APPROVED - ALL PHASES
Date: 2026-11-18
Gate 2 Approval: 2026-11-18
Related Requirements: AGT-007, AGT-008, AGT-009, AGT-010, AGT-011, BKD-006,
BKD-007, BKD-009
Related Architecture: `docs/architecture/AGT_Windows_Endpoint_Agent_Architecture.md`

## Context

The agent must maintain a secure, outbound-initiated connection to transmit
telemetry and receive policy updates and (future) commands (`AGT-007`,
`BKD-009`). Requirements call for bidirectional communication, heartbeats,
connection-loss detection, reconnection, and validation of backend messages.
The MVP targets 100 endpoints; Phase 2+ scales to 1,000 and 10,000+.

## Options Considered

1. **HTTPS REST request/response only.** Simple and firewall-friendly, but
   policy/command delivery needs polling or separate mechanisms, increasing
   latency and complexity for bidirectional control.
2. **gRPC over HTTP/2.** Strong typing and streaming, but heavier tooling and
   less universally simple to operate behind varied enterprise proxies.
3. **WebSocket over TLS (WSS).** Full-duplex over a single outbound connection
   that traverses typical proxies, with a simple framing model for telemetry,
   acks, policy, commands and heartbeats.

## Decision

Adopt **WebSocket over TLS (WSS)**, agent-initiated.

- The agent opens an outbound `wss://` connection and authenticates with its
  Agent ID and credentials during the handshake.
- Frame types: `telemetry_batch`, `ack`, `policy_update`, `command`,
  `command_result`, `heartbeat` and `health_report`.
- Telemetry is batched and acknowledged per batch with accepted, rejected and
  retryable item lists.
- Heartbeats plus missed-ack detection drive connection-loss detection and
  reconnection with exponential backoff and jitter.
- Authentication and message validation are enforced before processing; messages
  from unauthenticated or unauthorized sources are rejected.

## Trade-offs

- WSS is stateful per connection, so the backend must manage connection tracking
  and fan-out; this is bounded at MVP scale and horizontally scalable later.
- Compression and batching must be tuned to avoid head-of-line blocking on a
  single connection, particularly for P0 traffic.
- Proxies that break long-lived connections require robust reconnect logic.

## Security and Failure Impact

- TLS with certificate validation; credentials never sent in plaintext.
- Backend messages are validated before processing (`AGT-007`).
- Unacknowledged payloads remain buffered; retries reuse the same idempotency
  key.
- Permanent failures and exhausted retries route to the local DLQ and raise a
  health signal.

## Migration Path

The transport sits behind an adapter trait. An alternative gateway or broker
transport (for example gRPC streaming or a message broker bridge) can replace
WSS for Phase 2+ without changing Silver enrichment, buffering or the backend
normalization boundary.
