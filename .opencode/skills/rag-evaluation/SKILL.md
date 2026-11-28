---
name: rag-evaluation
description: Evaluating RAG retrieval, context, answers, citations, latency, cost and regressions. Owns the metric definitions.
---

# RAG Evaluation

Use when building evaluation datasets, measuring retrieval or answer quality, comparing configurations, or checking regressions. Other skills point here for metrics.

## Dimensions (report separately)
- **Retrieval:** Recall@k, Precision@k, MRR, NDCG (needs labelled relevant chunks or documents).
- **Context:** relevant, sufficient, non-redundant.
- **Answer:** correct, complete, faithful to the context, relevant to the question.
- **Citation:** sources exist, point to the right place, and support the claim.
- **Operational:** latency, token use, failure rate, cost.

Do not merge these into one score without saying what it means.

## Datasets
- Use realistic questions, including hard, ambiguous and unanswerable ones.
- Keep references and source documents traceable; version the dataset.
- Keep tuning data separate from held-out data; spot-check labels.
- Never invent reference answers.

## Methods
- Use deterministic metrics when labels exist.
- Use RAGAS or similar when the metric fits the question.
- Treat LLM-as-judge as an estimate; record the judge model and prompt.
- Use human review for ambiguous or high-impact cases.
- Read example failures, not only averages.

## Fair comparison
Same dataset and conditions; baseline first; one major change at a time; record models, prompts, chunking, retrieval and reranker settings; report sample size and uncertainty.

## Failure analysis
Classify by stage: extraction, chunking/metadata, embedding, retrieval/filtering, fusion/reranking, context assembly, generation, citations. Give examples as evidence.

## Report
Objective, dataset version, setup, metrics, results vs baseline, failures, limitations, recommendations. Never fabricate scores.
