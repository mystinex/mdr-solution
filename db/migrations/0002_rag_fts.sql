-- =============================================================================
-- DRAFT — D1: Lexical (FTS) index for MITRE RAG knowledge chunks
-- Target: Phase 1 (Windows MVP). Owner: @backend-engineer (DB). Status: DRAFT.
--
-- DO NOT APPLY until:
--   1) contracts/persistence/postgres-schema.manifest.json is updated with the
--      `content_tsv` (tsvector) column and `rag_chunks_content_tsv_gin` index, and
--   2) the persistence contract change is approved (Gate 3).
--
-- Forward-only, idempotent. Adds the lexical half of hybrid retrieval
-- (BM25/FTS) that fuses with the pgvector HNSW index via RRF (ADR-0006,
-- ADR-0014 Decision 2). See rag-implementation-plan §D1 / task R3.
-- =============================================================================

BEGIN;

-- Generated, stored tsvector over chunk text plus key technique metadata.
-- to_tsvector(regconfig, text) is IMMUTABLE, so it is valid in a generated column.
-- NOTE: 'english' stems tokens; switch to 'simple'::regconfig if technique IDs /
-- paths must be preserved verbatim.
ALTER TABLE mdr.rag_knowledge_chunks
  ADD COLUMN IF NOT EXISTS content_tsv tsvector
  GENERATED ALWAYS AS (
    to_tsvector(
      'english'::regconfig,
      coalesce(content, '') || ' ' ||
      coalesce(metadata->>'technique_id', '') || ' ' ||
      coalesce(metadata->>'technique_name', '') || ' ' ||
      coalesce(metadata->>'tactic', '')
    )
  ) STORED;

-- GIN index backing lexical retrieval. Combined at query time with the pgvector
-- HNSW index (rag_chunks_embedding_hnsw) and fused via RRF. Tenant/visibility
-- scoping uses mdr.rag_chunks_tenant_visibility (btree) from 0001_init.sql.
CREATE INDEX IF NOT EXISTS rag_chunks_content_tsv_gin
  ON mdr.rag_knowledge_chunks USING gin (content_tsv);

COMMIT;
