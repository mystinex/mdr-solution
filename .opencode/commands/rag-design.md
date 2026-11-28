---
description: Design or review the architecture for a RAG feature
agent: rag-architect
---

Design the RAG solution for the request below.

Request:
$ARGUMENTS

Return:
1. Proposed architecture and component boundaries
2. End-to-end data flow
3. Key design decisions and alternatives
4. Chunking, embedding, retrieval and reranking choices (where relevant)
5. Generation, grounding and citation approach (where relevant)
6. Failure modes, explicit timeout/fallback behavior (ensuring RAG failures never block detection or risk scoring), risks, and trade-offs
7. Implementation handoff with tasks, required `@mdr-contract` schemas, and test/evaluation acceptance criteria


