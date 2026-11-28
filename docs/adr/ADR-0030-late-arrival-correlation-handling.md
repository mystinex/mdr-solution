# ADR-0030: Late-Arrival Correlation Handling

Status: APPROVED - ALL PHASES
Date: 2026-11-18
Gate 2 Approval: 2026-11-18
Related Requirements: COR-006, AGT-008, SCL-003, REL-004
Related Architecture: `docs/architecture/MDR_Correlation_Architecture.md`,
`docs/architecture/AGT_Windows_Endpoint_Agent_Architecture.md`

## Context

Agents report P0 immediately but batch P1/P2 within configurable maximum
reporting delays. A correlation pattern whose window is shorter than a P1/P2
delay could miss events if correlation closed windows on arrival time. Detection
must remain correct without relying on a single global timer.

## Options Considered

1. **Arrival-time windows with fixed timers.** Simple, but misses late events and
   breaks short-window correlation.
2. **Event-time windows plus a late-event allowance.** Correct for delayed
   delivery; bounded extra state.
3. **Unbounded state retention.** Correct but unbounded cost and delayed cleanup.

## Decision

Adopt option 2, with correlation-critical escalation on the agent.

- Correlation windows and ordering use event occurrence time, never arrival time.
- Agents report correlation-critical events (identified by policy) immediately,
  bypassing P1/P2 batching.
- Correlation activities retain state beyond the template window for a
  configurable late-event allowance.
- A late signal whose event time is within the original window and that arrives
  before `window_end + late_event_allowance` is processed normally.
- Completed activities are not re-emitted; late signals append evidence to the
  existing finding/incident with an audit record.
- State is cleaned up per the configured retention/completion policy; expiry is
  explicit and no silent post-expiry modification occurs.

## Trade-offs

- Extra state and delayed finalization for `window_close` activities.
- Correlation-critical escalation increases immediate traffic but is bounded by
  the content-defined set.

## Security and Failure Impact

- Event-time evaluation and deduplication prevent duplicate findings.
- Explicit expiry audit preserves traceability for missed correlations.
- Allowance bounds prevent unbounded Redis growth.

## Migration Path

The allowance is per-template configuration; it can be tuned or removed without
changing the signal or finding contracts.
