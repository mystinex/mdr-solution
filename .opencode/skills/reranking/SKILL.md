---
name: reranking
description: Selecting and applying rerankers to reorder retrieved RAG candidates by relevance.
---

# Reranking

Use when designing or implementing a reranking stage, comparing retrieval-only with reranked results, or tuning candidate count, final context size or latency.

## Workflow
1. Get a retrieval-only baseline (see `hybrid-retrieval`).
2. Confirm the candidate set actually contains relevant content.
3. Choose a reranker that fits the domain, language and hosting limits.
4. Set how many candidates to rerank and how many to keep.
5. Score, sort, select, then compare against the baseline (see `rag-evaluation`).

## Guidance
- Reranking only reorders; it cannot recover documents retrieval missed.
- Cross-encoders give better relevance but cost more latency and compute.
- Keep chunk IDs, source metadata and original retrieval info after reranking.
- Do not treat scores as probabilities unless the model says so.
- Choose the candidate count and final context size from measured quality and the context budget, not convention.

## Failure cases
Relevant content missing from candidates, scores driven by term overlap, truncated inputs, duplicates in the final context, extra latency with no quality gain, metadata lost in transformation.
