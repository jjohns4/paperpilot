# Architecture Decisions

## Purpose

This document records fixed architecture decisions for PaperPilot Complete Beta.

## Frontend

Use:

- Next.js
- TypeScript
- Tailwind CSS
- shadcn/ui later if needed

Frontend responsibilities:

1. Landing page.
2. Upload UI.
3. Paper library.
4. Reading workspace.
5. PDF viewer area.
6. Paper Map tab.
7. Ask tab.
8. Read tab.
9. Notes tab.
10. Export UI.
11. Loading, empty, ready, asking, and error states.

Frontend must not call LLM providers directly.

## Backend

Use:

- FastAPI
- Python
- Pydantic
- SQLAlchemy

Backend layers:

- api
- schemas
- services
- repositories
- models
- providers
- parsers
- rag
- workers
- core

Rules:

1. Routers handle HTTP only.
2. Services hold business logic.
3. Repositories access database.
4. Providers call LLM or embedding APIs.
5. Parsers extract PDF content.
6. RAG modules handle chunking, retrieval, evidence packing, and answer grounding.
7. Workers handle long-running tasks.

## Database

Use PostgreSQL plus pgvector for Complete Beta.

Do not introduce another vector database unless explicitly approved.

## Worker

Use Redis plus Celery or RQ when background parsing is implemented.

Do not assume Docker Compose until the human confirms it is available.

## PDF Parsing

Use PyMuPDF first.

GROBID is optional only if needed for better academic structure extraction.

Do not start with a heavy parser stack.

## LLM and Embeddings

Use provider abstraction.

Required interfaces:

1. LLMProvider.
2. EmbeddingProvider.
3. MockProvider.

Business logic must not depend directly on one vendor SDK.

## RAG

RAG must be evidence-first.

Each chunk should preserve:

1. paper_id
2. chunk_id
3. page_start
4. page_end
5. section if known
6. text
7. embedding model
8. parser version if available

Answers must include citations.

If evidence is insufficient, answer:

The paper does not provide enough evidence for that answer.

## Agent

Use a controlled PaperReadingAgent.

Allowed conceptual tools:

1. search_paper
2. get_chunk
3. get_page_text
4. get_section
5. get_paper_map
6. save_note
7. list_notes
8. export_notes

No default web browsing.
No unbounded autonomy.
No hidden data-changing actions.
