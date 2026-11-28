# ADR-0025: Front-End Rendering and Real-Time Strategy

Status: APPROVED - ALL PHASES
Date: 2026-11-18
Gate 2 Approval: 2026-11-18
Related Requirements: UI-001, UI-002, UI-003, UI-004, UI-005, UI-006, UI-007,
  UI-008, API-005, DAT-004
Related Architecture: `docs/architecture/MDR_UI_Console_Architecture.md`,
`docs/architecture/MDR_Console_API_Architecture.md`,
`docs/architecture/MDR_End_to_End_Architecture.md`

## Context

Analysts need near-real-time incident awareness and safe rendering of untrusted
telemetry, with a client that stays in sync with the versioned API.

## Options Considered

1. **React/TypeScript SPA with a typed contract-first client, WebSocket push with
   durable catch-up and polling fallback.** Matches the API contract and the
   non-blocking real-time design.
2. **Server-rendered UI.** Viable but heavier to operate for the MVP and less
   aligned with the contract-first client.
3. **Polling only.** Simpler but fails the real-time experience target.

## Decision

- Build the console as a **React + TypeScript SPA** using a generated typed
  client from `contracts/` and TanStack Query for server state.
- Deliver real-time updates over **authenticated WebSocket** with a durable
  catch-up cursor and `catchup_truncated` REST refresh; fall back to polling.
- Render all telemetry through **XSS-safe** components (no raw HTML), with
  role/tenant guards on routes.
- WebSocket auth uses a short-lived single-use ticket (`ADR-0008` addendum).

## Trade-offs

- SPA + typed client adds build tooling, offset by contract drift elimination.
- Real-time push adds connection state, mitigated by catch-up and polling
  fallback.

## Consequences

- `@mdr-contract` defines frame schemas and the catch-up cursor contract.
- Frontend tests cover XSS payloads, reconnect/catch-up and role guards.
