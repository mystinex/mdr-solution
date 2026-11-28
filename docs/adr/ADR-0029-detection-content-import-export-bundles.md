# ADR-0029: Detection Content Import/Export Bundles

Status: APPROVED - ALL PHASES
Date: 2026-11-18
Gate 2 Approval: 2026-11-18
Related Requirements: DET-004, API-009, UI-006
Related Architecture: `docs/architecture/MDR_Detection_Architecture.md`,
`docs/architecture/MDR_Console_API_Architecture.md`,
`docs/architecture/MDR_UI_Console_Architecture.md`

## Context

Detection content (Event Templates, Pattern Maps, Pattern Templates, Correlation
Maps, Correlation Templates) is versioned configuration stored in PostgreSQL.
A full in-console editor is a Phase 2+ deliverable, but the MVP still needs a way
to author content outside the console and load it safely.

## Options Considered

1. **Full in-console editor in MVP.** Rich authoring, but large UI/validation
   scope.
2. **Import/export versioned bundles.** GitOps-friendly authoring with
   validate-before-activate; small UI surface.
3. **Manual database changes only.** Error-prone and unauditable.

## Decision

Adopt option 2.

- PostgreSQL remains the system of record for detection content.
- Authorized interfaces can export versioned content bundles and import new
  versions.
- Imported bundles are schema-validated before activation; invalid content is
  rejected with a reason.
- Import/export is role-restricted (`rule_admin`/`tenant_admin`) and audited.
- The full content editor remains Phase 2+.

## Trade-offs

- Authoring happens outside the console (files/repo), requiring bundle format
  discipline.
- Import/export adds validation and audit paths but avoids editor complexity.

## Security and Failure Impact

- Validation before activation prevents malformed content from running.
- Role restrictions and audit preserve least privilege and traceability.
- A bad bundle is rejected without affecting active content.

## Migration Path

Bundles are versioned artifacts; a future in-console editor can read/write the
same format without changing storage or activation.
