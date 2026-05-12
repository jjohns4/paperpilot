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

1. Upload UI.
2. Paper library.
3. Reading workspace.
4. PDF viewer area.
5. Paper map display.
6. Ask panel.
7. Source inspection.
8. QA history.
9. Loading, empty, ready, asking, parsing, and error states.

Frontend must not call model providers directly.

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
3. Repositories access the database.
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

1. papers.
2. paper pages.
3. paper chunks.
4. paper maps.
5. QA histories.
6. notes when introduced.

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
5. export jobs if needed later.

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

Current real routes use DashScope / Qwen.

Required interfaces:

1. LLMProvider.
2. EmbeddingProvider.
3. MockProvider.

Business logic must not depend directly on one vendor SDK.

## Agent Architecture

PaperPilot is not yet a full agent product.

Future controlled agent work may use bounded tool calls and evidence-first workflows.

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

Do not split the first deploy across separate managed platforms.
