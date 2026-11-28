# ADR-0004: Custom Encrypted Credential Store and Rotation

Status: APPROVED - ALL PHASES
Date: 2026-11-18
Gate 2 Approval: 2026-11-18
Related Requirements: AGT-006, AGT-012, AGT-013, BKD-002, BKD-008
Related Architecture: `docs/architecture/AGT_Windows_Endpoint_Agent_Architecture.md`

## Context

The agent must securely store the Agent ID and agent-specific credentials
received at registration so they are not recoverable by non-privileged users,
must not expose them in logs or configuration, and must support renewal and
revocation (`AGT-006`). Local sensitive data must be encrypted at rest
(`AGT-013`).

## Options Considered

1. **Windows Credential Manager.** OS-integrated and simple, but limits schema
   control and bulk secret handling, and complicates consistent cross-platform
   abstraction for Phase 2+.
2. **Plain encrypted file with a hardcoded or config key.** Rejected: weak key
   management and secret exposure risk.
3. **Custom encrypted store.** Application-level encryption with OS-protected
   keys, giving control over schema, rotation and cross-platform abstraction.

## Decision

Adopt option 3.

- Secrets are encrypted with AES-256-GCM; the data key is protected by Windows
  DPAPI/CNG (never stored alongside ciphertext in plaintext).
- The store holds the Agent ID, credentials, device identity references and
  other secrets.
- Decryption occurs only when required for authorized processing or
  transmission.
- Rotation: the backend may authorize credential renewal; the agent adopts new
  credentials with an overlap window so in-flight transmissions are not lost,
  then retires the old credentials.
- Revoked credentials are removed and no longer used; re-registration is
  reconciled by device identity.
- Secrets, tokens and keys never appear in logs or plaintext configuration.

## Trade-offs

- Custom storage requires careful key management and migration handling versus
  relying on the OS credential vault.
- Overlap-window rotation adds temporary dual-credential handling complexity.

## Security and Failure Impact

- Non-privileged users cannot read the encrypted store or protected key.
- Corrupted or unavailable keys fail closed without exposing protected data.
- Rotation overlap prevents authentication gaps during renewal.

## Migration Path

The credential store sits behind a trait; Phase 2+ can bind the key-protection
layer to Linux/macOS keystores while keeping the same storage contract.
