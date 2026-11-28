# ADR-0006: pgvector + PostgreSQL FTS for MVP RAG Retrieval

Status: APPROVED - ALL PHASES
Date: 2026-11-18
Gate 2 Approval: 2026-11-18
Related Requirements: MIT-001..MIT-011, MDR-006, MDR-014
Related Architecture: `docs/architecture/MDR_End_to_End_Architecture.md`

## Context

The MITRE ATT&CK RAG capability needs hybrid (lexical + vector) retrieval with
tenant/knowledge metadata filters, reranking and evidence-grounded generation,
while the MVP avoids introducing new infrastructure unless required
(`mdr-system-architecture`). The corpus is a curated ATT&CK knowledge base, not
tenant-scale user content.

## Options Considered

1. **Dedicated vector database** (e.g., a standalone vector cluster). Strong
   vector performance but adds a new stateful component to operate, back up and
   secure in the single-host MVP.
2. **pgvector inside PostgreSQL** plus PostgreSQL full-text search. Reuses the
   existing system of record, keeps one backup/security model, and supports
   metadata filters in SQL.
3. **pgvector only** without lexical retrieval. Simpler but loses exact
   technique-ID/keyword matching quality.

## Decision

Adopt option 2: **pgvector + PostgreSQL full-text search** in the MVP.

- Embeddings stored in PostgreSQL via pgvector; lexical search via `tsvector`.
- Hybrid fusion combines lexical and vector candidates before reranking.
- Tenant and knowledge-visibility filters are applied in SQL before reranking
  and generation.
- The retrieval layer sits behind an interface so Phase 2+ can move to a
  dedicated vector store without changing callers.

## Trade-offs

- pgvector performance is below specialized vector databases at very large
  scale; acceptable for the ATT&CK corpus and MVP load.
- Hybrid fusion adds ranking logic and tuning effort.
- Using PostgreSQL for both SoR and vectors couples load; mitigated by indexing
  and read replicas in Phase 2+.

## Security and Failure Impact

- Metadata filters enforce tenant isolation before retrieval and generation.
- Retrieved chunks are treated as untrusted data in prompts.
- Retrieval outage degrades enrichment only; detection and scoring proceed
  (non-blocking).

## Migration Path

Swap the retrieval adapter for a dedicated vector store in Phase 2+ without
changing RAG pipeline contracts.
