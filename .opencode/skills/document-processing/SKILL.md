---
name: document-processing
description: Extracting, normalizing, validating and preserving metadata from documents in a RAG ingestion pipeline.
---

# Document Processing

Use when adding a document format, designing or changing ingestion, or investigating missing text, bad reading order, broken tables or lost metadata.

## Workflow
1. Validate the file (type, size, integrity).
2. Pick the parser for the actual file type.
3. Extract text and structure.
4. Normalize without removing meaningful content.
5. Check extraction quality.
6. Output one consistent representation for chunking, with failures recorded.

## Metadata to keep (when available)
Document ID, filename and source, file type and content hash, page or page range, section or heading, table/figure IDs and captions, trustworthy timestamps, tenant/owner/access fields, parser name and version.
Do not invent missing metadata. Keep source metadata separate from pipeline-generated metadata.

## Extraction
- Check the parser keeps reading order, headings, lists and tables.
- Scanned PDFs need OCR or a document-understanding path.
- Keep tables structured when row/column relationships matter.
- Do not blindly strip headers, footers or boilerplate.
- Use OCR or vision for images only when the use case needs it.
- Link extracted content back to its page or region when possible.

## Normalization
- Fix line endings and accidental whitespace only.
- Do not join unrelated paragraphs or split sentences.
- Never remove symbols, units or identifiers that carry meaning.
- Keep the raw extraction when practical, for diagnosis.

## Check before handing off
Meaningful text present, no missing pages, sensible reading order, readable tables, no encoding errors, metadata kept, re-processing creates no duplicates, failures reported clearly.

## Scope
Chunk size and splitting are in `chunking-strategies`; embeddings and indexing are in `embedding-management`.
