---
name: rag-testing
description: Test guidance for RAG ingestion, chunking, embeddings, retrieval, reranking, generation, citations and end-to-end flows.
---

# RAG Testing

Use when implementing or changing a pipeline stage, investigating a defect, adding regression tests, or validating integration. Quality metrics belong in `rag-evaluation`, not here.

## Layers
- **Unit:** normalization and metadata, chunk boundaries, embedding validation, query/filter/fusion logic, reranker mapping, context assembly, citation format, config and error handling. Use fixtures and mocks.
- **Integration:** parser to chunker, chunks to index, retrieval from the vector store, hybrid fusion, reranking keeping IDs, context to generation, API and streaming. Use isolated test collections and credentials.
- **End-to-end:** submit a document, index it, ask a question it can answer, check the answer and sources, update or delete if supported. Avoid live paid models except in explicit smoke tests.

## Cases to cover
Empty, corrupt, unsupported and very large documents; scanned PDFs and tables; bad metadata; duplicate ingestion and updates; embedding timeouts and wrong dimensions; empty results and strict filters; duplicate candidates; reranker failure; no relevant context; prompt-injection-like context; LLM timeout, bad output and stream interruption; wrong citations; unauthorized documents excluded.

## Principles
- Test behaviour and contracts, not internals.
- Keep tests repeatable and order-independent.
- Cover failure paths as well as success.
- Keep a regression test for each fixed defect.
- Never weaken or delete a valid test to make code pass.

## Test data
Synthetic or approved non-sensitive documents, no secrets, identifiable test IDs, test indexes isolated from real data, cleanup that cannot touch non-test data.

## Reporting
State what ran, the environment, passed/failed/skipped, and known gaps. Never claim a test passed if it was not run.
