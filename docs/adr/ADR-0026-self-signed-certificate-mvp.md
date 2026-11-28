# ADR-0026: Self-Signed Certificate for MVP Agent Transport

Status: APPROVED - ALL PHASES
Date: 2026-11-18
Gate 2 Approval: 2026-11-18
Related Requirements: AGT-007, SEC-001, SEC-002
Related Architecture: `docs/architecture/AGT_Windows_Endpoint_Agent_Architecture.md`,
`docs/architecture/MDR_Backend_Gateway_Architecture.md`,
`docs/architecture/MDR_End_to_End_Architecture.md`

## Context

The MVP terminates agent WebSocket-over-TLS (WSS) traffic at the backend
gateway. Provisioning a public CA certificate adds operational cost and
dependency for a single-host MVP. The agent must still validate server identity
and must never silently accept an unauthenticated peer.

## Options Considered

1. **Public CA certificate.** Strong trust, no agent-side trust distribution, but
   requires a domain and CA issuance/rotation for the MVP.
2. **Self-signed certificate with agent trust/pinning.** Low operational cost;
   requires distributing the certificate or its SPKI pin to agents.
3. **Disable certificate validation.** Simplest, but exposes the agent to
   man-in-the-middle attacks and is unacceptable.

## Decision

Adopt option 2 for the MVP.

- The backend may present a deployment-provided self-signed certificate.
- The agent trusts the certificate through configured CA trust or SPKI pinning,
  provisioned at enrollment/registration.
- Certificate validation is never disabled.
- Certificate rotation is planned so agents adopt a new pin/CA before the old
  certificate expires; overlap windows avoid mass disconnect.
- A certificate-expiry alert is emitted ahead of expiry so operators rotate
  before agents lose connectivity.
- Phase 2+ moves to a publicly trusted certificate and mTLS.

## Trade-offs

- Self-signed certificates avoid CA cost but shift trust distribution to
  enrollment and policy.
- Pin/CA rotation must be coordinated or agents lose connectivity.
- Browser-based console access still needs a trusted certificate or an explicit
  operator exception; this ADR covers agent transport only.

## Security and Failure Impact

- Agents reject untrusted peers; disabling validation is prohibited.
- A compromised self-signed key affects all agents trusting it, so key custody
  and rotation are mandatory.
- Lost pin updates are recoverable through re-enrollment.

## Migration Path

Transport sits behind an adapter. Replacing the self-signed certificate with a
public CA/mTLS does not change the Silver contract or domain logic.
