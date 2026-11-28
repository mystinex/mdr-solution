# ADR-0017: Console API Versioning and Contract-First Authoring

Status: APPROVED - ALL PHASES
Date: 2026-11-18
Gate 2 Approval: 2026-11-18
Related Requirements: API-001, API-002, API-009
Related Architecture: `docs/architecture/MDR_Console_API_Architecture.md`,
`docs/architecture/MDR_End_to_End_Architecture.md`

## Context

The analyst/admin console and machine consumers depend on a stable HTTP API.
Endpoints must evolve without breaking deployed clients, and the platform must
keep a single source of truth for request/response shapes across frontend,
backend and tests.

## Options Considered

1. **URL path versioning (`/api/v1`).** Simple, cacheable, easy to route and
   debug.
2. **Header/negotiated versioning.** Cleaner URLs but harder to observe and
   cache; more error-prone for clients.
3. **Unversioned API with additive-only changes.** Rejected: no safe path for
   breaking changes.

## Decision

Adopt **URL path versioning** with `/api/v1` and **contract-first authoring**:

- OpenAPI 3.1 documents and JSON schemas live in `contracts/` and are the single
  source of truth; generated models/clients are never hand-edited.
- Within a major version, changes are additive; breaking changes require a new
  major path (`/api/v2`) with a deprecation window.
- The Console API container serves the versioned surface and delegates domain
  logic; it does not own detection or scoring.

## Trade-offs

- Path versioning duplicates routing surface during migrations, but is the
  lowest-risk option for a small MVP team.
- Contract-first adds a generation step to CI, offset by eliminating
  frontend/backend drift.

## Consequences

- `@mdr-contract` owns the OpenAPI/schema artifacts and generated outputs.
- CI validates generated clients and schema compatibility before merge.
