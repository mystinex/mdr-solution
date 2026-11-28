# ADR-0001: Device Profile Collection and Refresh Lifecycle

Status: APPROVED - ALL PHASES
Date: 2026-11-18
Gate 2 Approval: 2026-11-18
Related Requirements: AGT-003, AGT-006, BKD-003, BKD-004, NRM-003
Related Architecture: `docs/architecture/AGT_Windows_Endpoint_Agent_Architecture.md`

## Context

The agent must collect and maintain a device profile containing hostname, IP
address, MAC address, operating system version, hardware details and a stable
device ID (`AGT-003`). The backend must create, associate and update the profile
without creating duplicates during reconnection or restart (`BKD-003`).

The profile is used for registration, normalization enrichment, analyst
visibility and device identity reconciliation. It changes over time as networks,
hostnames, OS versions and hardware change.

## Options Considered

1. **Registration-only profile.** Send the profile once at registration. Simple,
   but stale profiles and missed network changes violate `AGT-003` and degrade
   investigation quality.
2. **Continuous polling and streaming.** Poll frequently and stream every
   observation. Accurate but generates unnecessary traffic and buffer pressure.
3. **Scheduled refresh with change detection and coalescing.** Collect on a
   configurable interval plus event triggers, emit only material changes, and
   retain only the latest snapshot while offline.

## Decision

Adopt option 3.

- The agent maintains a stable device identity in a protected local store.
- The initial profile is sent during registration.
- The agent refreshes on a configurable schedule (default 5 minutes) and on
  network, hostname, OS or resume triggers.
- The agent compares snapshots and sends a versioned full snapshot only when a
  material attribute changes.
- Offline changes are coalesced; only the latest snapshot is retained for
  delivery.
- The backend upserts by tenant-scoped device identity and reconciles
  re-registration rather than creating duplicates.
- Profile delivery is agent-push only; the backend never initiates an inbound
  connection to fetch a profile.
- Missing attributes are reported as unavailable and do not block registration.

## Trade-offs

- Full-snapshot updates are larger than field-level deltas but simplify
  reconciliation and missing-field handling.
- A 5-minute default refresh introduces bounded staleness for non-triggered
  changes; policy can tune the interval.
- Coalescing offline changes loses intermediate profile history; the current
  state is the operational requirement, and audit records preserve material
  identity events.
- Stable local identity requires protected storage and reinstall reconciliation
  logic.

## Security and Failure Impact

- Profile payloads exclude secrets, enrollment tokens and credentials.
- Profile data remains tenant-scoped.
- Partial OS query failures degrade the profile but never block event
  collection or registration.
- Retries reuse the same profile version and idempotency key, preventing
  duplicate backend updates.
- Reinstall or credential renewal is reconciled through re-registration and
  device identity rather than silent profile duplication.

## Migration Path

The profile schema is versioned and extensible. Linux, macOS and server
collectors can implement the same collection and refresh contract while adding
OS-specific attributes. The backend reconciliation model does not depend on
Windows-specific fields.
