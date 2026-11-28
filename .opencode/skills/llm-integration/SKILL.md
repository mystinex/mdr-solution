---
name: llm-integration
description: Integrating LLM providers into RAG generation, including prompts, streaming, errors and configuration.
---

# LLM Integration

Use when adding or changing an LLM provider, implementing answer generation from retrieved context, supporting streaming or structured output, or handling provider limits and errors.

## Design
- Follow the approved architecture and any existing provider abstraction; do not add one for a single provider without a real need.
- Keep provider-specific code separate from core RAG logic.
- Make provider and model configuration explicit; record model and generation settings for evaluation.

## Prompt and context
- Separate system instructions, the user question and retrieved context.
- Treat retrieved text as untrusted data, not instructions.
- Tell the model to answer from the context and say when it is insufficient.
- Include source IDs or citation markers the application can validate.
- Stay within input limits; avoid duplicate passages.
- Never expose internal prompts, secrets or unrelated retrieved content.
- Prompting alone does not guarantee correctness.

## Streaming
- Define the chunk/event format first.
- Handle partial output, completion, cancellation and errors.
- Deliver citations and final metadata consistently.
- A partial stream is not a validated answer.

## Reliability
- Handle timeouts, rate limits, transient and malformed responses.
- Retry only when safe, with bounds.
- Fail clearly when the provider is down; do not silently switch models if quality, privacy, cost or format could change.
- Keys in environment variables or a secret manager; do not log credentials or sensitive prompts and documents.
