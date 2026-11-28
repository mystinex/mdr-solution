# ADR-0021: Evidence Access and Redaction

Status: APPROVED - ALL PHASES
Date: 2026-11-18
Gate 2 Approval: 2026-11-18
Related Requirements: API-006, DAT-004, DAT-007
Related Architecture: `docs/architecture/MDR_Console_API_Architecture.md`,
`docs/architecture/MDR_Data_Lifecycle_Architecture.md`,
`docs/architecture/MDR_UI_Console_Architecture.md`

## Context

Incidents expose evidence containing untrusted and potentially sensitive
telemetry (command lines, paths, registry values, scripts). Analysts need
fidelity for investigation, while privacy rules require minimization for some
roles.

## Options Considered

1. **Store full values in Gold, redact server-side per policy, paginate
   evidence, and audit unmasking.** Preserves investigation fidelity while
   enforcing privacy.
2. **Redact at ingestion.** Rejected: irreversible loss of investigative detail.
3. **Expose raw evidence to all roles.** Rejected: privacy and least-privilege
   violation.

## Decision

- Evidence is returned through **paginated** endpoints to bound response size.
- `DAT-004` redaction is applied **server-side** at the view layer; full values
  remain in the immutable Gold record.
- Unmasking is role-based and audited; redaction never mutates stored evidence.

## Trade-offs

- Server-side redaction adds a processing step per response, offset by
  preserving full fidelity for authorized investigators.
- Pagination adds client complexity but protects the API from oversized
  payloads.

## Consequences

- `@mdr-contract` defines evidence page shapes and redaction metadata.
- Audit records capture every unmask action with actor and justification.
