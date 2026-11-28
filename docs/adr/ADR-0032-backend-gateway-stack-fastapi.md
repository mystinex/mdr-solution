# ADR-0032: Backend Gateway Stack for MVP (FastAPI/Python)

Status: APPROVED - ALL PHASES
Date: 2026-11-18
Gate 2 Approval: 2026-11-18
Related Requirements: BKD-001, BKD-005, BKD-009, NRM-010
Related Architecture: `docs/architecture/MDR_Backend_Gateway_Architecture.md`,
`docs/architecture/MDR_End_to_End_Architecture.md`

## Context

A proposal considered replacing the backend gateway with Next.js/Node.js
instead of the FastAPI/Python stack. The gateway authenticates agents, validates
Silver, archives payloads, dedupes and publishes to the bus. The rest of the
backend (normalization, detection, correlation, risk scoring, RAG) is Python.

## Options Considered

1. **Keep FastAPI/Python gateway.** Unified stack; reuses Pydantic Silver/OCSF
   models and broker adapters; no polyglot operational burden.
2. **Next.js/Node.js gateway.** Possible, but Next.js is a UI framework and a poor
   fit for high-throughput WSS ingestion; duplicates validation models and splits
   the data plane across languages.
3. **Dedicated Node gateway (non-Next.js).** Viable only with strong TS expertise;
   still duplicates schemas and adds operational cost.

## Decision

Adopt option 1 for the MVP: keep the FastAPI/Python gateway. Do not use Next.js
for backend ingestion. Next.js remains the console frontend framework only.

## Trade-offs

- A single-language backend is simpler to operate and validate.
- Teams with strong TypeScript skills may revisit this in Phase 2+.

## Security and Failure Impact

- Reusing Pydantic models keeps Silver validation consistent with normalization.
- One runtime reduces deployment and patching surface.

## Migration Path

The gateway sits behind a transport/adapter boundary; a future gateway rewrite
would not change the Silver contract or downstream services.
