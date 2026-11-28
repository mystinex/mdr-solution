---
name: hybrid-retrieval
description: Combining keyword and vector retrieval, query handling, filtering, result fusion and retrieval diagnostics.
---

# Hybrid Retrieval

Use when designing or implementing hybrid search, comparing vector-only, keyword-only and combined retrieval, or diagnosing retrieval misses and poor ranking.

## Workflow
1. Define the query types and what counts as relevant.
2. Start with the simplest method as a baseline.
3. Retrieve candidates from each method with the same filters.
4. Fuse the candidates, then optionally rerank (see `reranking`).
5. Evaluate on representative queries (see `rag-evaluation`).

## Methods
- **Keyword/BM25:** exact phrases, names, identifiers, codes, rare terms.
- **Vector:** related meaning with different wording.
- Neither is always better; the corpus and queries decide.
- Make sure preprocessing does not strip domain tokens or identifiers.

## Fusion
- Use Reciprocal Rank Fusion when score scales differ; score-based fusion only if scores are calibrated.
- Deduplicate by stable chunk or document ID.
- Keep source, rank and retrieval metadata for debugging.
- Tune candidate counts and fusion settings with evaluation data.

## Query handling
- Keep the original query.
- Rewrite, expand or decompose only with a clear reason, and never drop names, numbers, dates or constraints.
- Keep the link between subqueries and their results.

## Filtering and access
Apply tenant, user and access filters to every retrieval branch, consistently. Never retrieve unauthorized content and rely on the prompt to hide it.

## Diagnosing a failed query
Check: original vs transformed query, candidates from each branch, filters applied, ranks and scores before fusion, dedup and fusion output, and whether the answer exists in the indexed corpus at all.
