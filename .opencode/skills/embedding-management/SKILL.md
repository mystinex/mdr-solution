---
name: embedding-management
description: Selecting, generating, versioning and maintaining embeddings for RAG indexing and queries.
---

# Embedding Management

Use when choosing or replacing an embedding model, implementing embedding generation, configuring dimensions or batching, or planning re-embedding.

## Model selection
Compare candidates on the real domain and queries (see `rag-evaluation`). Consider language, domain vocabulary, max input length and truncation, vector dimension and storage, throughput, rate limits, cost, hosting and privacy, and licensing. Do not pick by leaderboard alone.

## Consistency rules
- Documents and queries must use compatible models, preprocessing and normalization.
- Record model name, provider, version and settings.
- A change in model, dimension or preprocessing is an index compatibility change.
- Never mix vectors from incompatible models in one index unless the design supports it.

## Generation
1. Prepare input with documented, consistent preprocessing.
2. Batch within provider limits; retry transient errors a bounded number of times.
3. Validate vector count, dimensions and values.
4. Attach vectors to the correct chunk IDs and metadata.
5. Record model and processing versions.

Never silently skip failed items or attach a vector to the wrong chunk.

## Index lifecycle
- Replace vectors via controlled re-indexing or a versioned index, not mixing.
- Verify the new index is complete before switching queries; keep a rollback path.
- Handle updates and deletions so no stale or duplicate vectors remain.

## Operations
- Keys in environment variables or a secret manager; do not log secrets or raw sensitive text.
- Monitor failures, latency and cost.
- Cache only with keys that include model version and exact input.
- Keep batch size and provider settings configurable.
