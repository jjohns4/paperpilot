---
name: rag-quality-review
description: Use for PDF ingestion, chunking, embeddings, retrieval, citations, grounded answering, and RAG evaluation.
---

# RAG Quality Review Skill

## When to Use

Use for ingestion, retrieval, answer generation, citations, and evaluation.

## Goal

Ensure paper answers are evidence-grounded and inspectable.

## Locked RAG Stack

- PyMuPDF page text.
- custom section heuristics.
- PostgreSQL full-text search.
- pgvector semantic search.
- simple score fusion.
- citation-required generation.

## Required Chunk Metadata

- paper_id
- chunk_id
- page_start
- page_end
- section if known
- text
- embedding_model
- parser_version if available

## Required Answer Fields

- answer
- citations
- confidence
- uncertainty
- follow_up_questions

## Hard Rules

1. Do not answer paper-specific questions without retrieved evidence.
2. Do not drop page metadata.
3. Do not hide retrieved evidence from debugging.
4. Do not claim unsupported conclusions.
5. Do not add external vector databases.
6. Do not add external rerankers.
7. If evidence is insufficient, say:
   The paper does not provide enough evidence for that answer.

## Output Format

- Retrieval behavior:
- Citation behavior:
- Unsupported-answer behavior:
- Risks:
