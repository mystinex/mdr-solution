---
name: chunking-strategies
description: Choosing and tuning chunking methods for RAG documents while preserving context and metadata.
---

# Chunking Strategies

Use when selecting or changing a chunking method, tuning size or overlap, handling tables or structured documents, or diagnosing retrieval failures caused by chunk boundaries.

## Workflow
1. Inspect the extracted content and the likely question types.
2. Start with a simple baseline, then compare any more advanced strategy against it.
3. Set chunk size, overlap and boundary rules.
4. Attach metadata to every chunk.
5. Check sample chunks by eye, then measure with `rag-evaluation`.
6. Record the settings and why they were chosen.

## Strategies
- **Fixed-size:** simple baseline for uniform text.
- **Recursive / structure-aware:** split on headings and paragraphs first, then sentences.
- **Semantic:** only when topic shifts matter and the extra complexity pays off.
- **Document-specific:** for tables, code, financial statements, legal clauses.
- **Parent-child:** small chunks for matching, linked to larger parent sections for context.

## Design rules
- Do not split a sentence, table row or logical unit if avoidable.
- Keep headings attached to their content.
- Use overlap only to preserve boundary context; too much creates duplicates.
- Set size from content density, embedding input limit and the context budget.
- Keep table headers with their rows.
- Do not merge unrelated sections.
- Keep chunk IDs stable for updates and traceability.

## Metadata
Keep what is needed to trace back to the source (document ID, chunk ID, page, section, content type, access fields). Store only metadata with a defined use.

## Failure signs
Facts split across chunks, mixed-topic chunks, detached headings, tables without column labels, repeated results from heavy overlap, chunks too large or too small.

## Scope
Extraction is in `document-processing`; embedding settings are in `embedding-management`.
