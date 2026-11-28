# ADR-0028: Policy-Update-Only Agent Control for MVP

Status: APPROVED - ALL PHASES
Date: 2026-11-18
Gate 2 Approval: 2026-11-18
Related Requirements: BKD-007, AGT-010, AGT-011
Related Architecture: `docs/architecture/AGT_Windows_Endpoint_Agent_Architecture.md`,
`docs/architecture/MDR_Backend_Gateway_Architecture.md`

## Context

The backend can send control messages to agents over the authenticated
connection. Remote command execution (health, diagnostics, remediation) adds
security and implementation scope. The MVP needs only policy updates so agents
can receive collection, resource and correlation-critical configuration.

## Options Considered

1. **Full command surface in MVP.** Maximum control, but larger attack surface
   and implementation effort.
2. **Policy updates only.** Meets MVP needs; command execution stays designed but
   feature-gated off.
3. **No backend-initiated control.** Agents would poll or rely on static config,
   losing timely policy changes.

## Decision

Adopt option 2.

- The only backend-initiated agent operational action in the MVP is a policy
  update.
- The agent validates policy version, integrity and schema support before atomic
  application, and reports the applied version; invalid policy is rejected and
  the previous policy remains active.
- Initial policy is loaded from a default deployment location into the policy
  store before distribution.
- Command execution remains designed and feature-gated off (`AGT-011`).

## Trade-offs

- Limited operational control in the MVP; diagnostics require logs/health
  reports.
- The policy channel must carry all MVP-tunable behavior (thresholds, batching,
  correlation-critical classes).

## Security and Failure Impact

- A smaller control surface reduces endpoint risk.
- Policy updates are authenticated, authorized and audited.
- A failed update leaves the prior policy active.

## Migration Path

The command dispatcher seam already exists; enabling commands later does not
change the policy path or Silver contract.
