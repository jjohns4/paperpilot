# Architecture Decisions

## Purpose

This document records fixed architecture decisions for PaperPilot Complete Beta.

For exact stack authority, see:

- docs/07_TECH_STACK_LOCK.md

## Frontend Architecture

Use:

- Next.js App Router
- TypeScript
- Tailwind CSS
- shadcn/ui
- react-pdf / PDF.js
- npm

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
11. Loading, empty, ready, asking, parsing, and error states.

Frontend must not call LLM providers directly.

## Backend Architecture

Use:

- Python 3.11
- FastAPI
- Pydantic v2
- SQLAlchemy 2.x
- Alembic
- pytest
- ruff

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

1. Routers handle HTTP input and output only.
2. Services contain business logic.
3. Repositories access database.
4. Providers call LLM or embedding APIs.
5. Parsers extract PDF content.
6. RAG modules handle chunking, retrieval, evidence packing, and answer grounding.
7. Workers handle long-running jobs.
8. API schemas must be explicit.
9. Error responses must be structured.
10. Secrets must never be committed.

## Database Architecture

Use:

- PostgreSQL 16
- pgvector

The database stores:

1. users if authentication is implemented.
2. papers.
3. paper pages.
4. paper chunks.
5. paper maps.
6. chat sessions and messages.
7. notes.
8. job status records.

Do not introduce another vector database in Complete Beta.

## Worker Architecture

Use:

- Redis
- RQ

Workers handle:

1. PDF parsing.
2. chunk generation.
3. embedding generation.
4. paper map generation.
5. export jobs if needed.

Do not use Celery in Complete Beta.

## PDF Parsing Architecture

Use:

- PyMuPDF

Structure extraction uses:

- page text extraction.
- custom section detection heuristics.
- metadata preservation.

Do not use GROBID in Complete Beta.

Do not implement OCR in Complete Beta.

## RAG Architecture

Use:

1. PostgreSQL full-text search.
2. pgvector semantic search.
3. simple score fusion.
4. metadata filtering.
5. evidence-pack construction.
6. citation-required answer generation.

Every chunk must preserve:

1. paper_id.
2. chunk_id.
3. page_start.
4. page_end.
5. section if known.
6. text.
7. embedding_model.
8. parser_version if available.

## LLM Architecture

Use provider abstraction.

Required interfaces:

1. LLMProvider.
2. EmbeddingProvider.
3. MockProvider.

Business logic must not depend directly on one vendor SDK.

## Agent Architecture

Use a controlled PaperReadingAgent.

Allowed conceptual tools:

1. search_paper.
2. get_chunk.
3. get_page_text.
4. get_section.
5. get_paper_map.
6. save_note.
7. list_notes.
8. export_notes.

No default web browsing.
No unbounded autonomy.
No hidden data-changing actions.

## Deployment Architecture

Complete Beta deployment target:

- single-machine Docker Compose.

Services:

1. frontend.
2. backend.
3. postgres.
4. redis.
5. upload storage volume.

Do not split the Complete Beta deployment across separate managed platforms.
