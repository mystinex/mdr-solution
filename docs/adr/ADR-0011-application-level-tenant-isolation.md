# ADR-0011: Application-Level Tenant Isolation for the MVP

Status: APPROVED - ALL PHASES
Date: 2026-11-18
Gate 2 Approval: 2026-11-18
Related Requirements: BKD-004, IAM-001, IAM-004, DAT-001, MDR-011
Related Architecture: `docs/architecture/MDR_Backend_Gateway_Architecture.md`

## Context

Every table, Redis key, stream message, RAG filter and API must be scoped by
`tenant_id`, and cross-tenant access must be rejected and audited (`BKD-004`).
The MVP is single-host with a small schema; the platform must add defense in
depth later without rewrites.

## Options Considered

1. **PostgreSQL row-level security (RLS) from day one.** Strong database-level
   enforcement, but adds policy authoring, connection-role management and
   migration complexity during rapid MVP iteration.
2. **Application-level enforcement with `tenant_id` leading composite
   keys/indexes.** Simple to build and test, with tenant scoping in every query
   and repository.
3. **No explicit isolation relying on queries.** Rejected: unsafe.

## Decision

Adopt option 2 for the MVP: **application-level isolation with `tenant_id`
leading composite keys and indexes**, plus mandatory tenant scoping in
repositories, API claim validation and Redis key namespaces.

- `tenant_id NOT NULL` is the leading column in composite primary keys and
  indexes on tenant-scoped tables.
- APIs derive `tenant_id` from verified JWT claims and reject path/body
  mismatches.
- Redis keys use `tenant:{tenant_id}:...`; streams carry `tenant_id`.
- RAG retrieval applies tenant/knowledge metadata filters before reranking and
  generation.

## Trade-offs

- Application-level enforcement depends on developer discipline and tests;
  mitigated by shared repository helpers and cross-tenant integration tests.
- RLS would provide stronger defense in depth but slows MVP iteration.

## Security and Failure Impact

- Cross-tenant access attempts are rejected and audited.
- Defense-in-depth RLS is planned for Phase 2+ on top of the same keys.

## Migration Path

Enable PostgreSQL RLS on tenant-scoped tables in Phase 2+ using the existing
`tenant_id` columns and connection-role separation, without changing repository
contracts.
