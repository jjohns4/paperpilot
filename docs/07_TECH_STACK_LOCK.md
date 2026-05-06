# Tech Stack Lock

## Purpose

This document locks the PaperPilot Complete Beta technical stack.

This file exists to prevent ambiguity, dependency drift, late-stage rewrites, and architecture confusion.

If another document says "optional", "eventually", "or", "later decide", or "if needed" for a core technology, this file wins.

## Product Target

PaperPilot Complete Beta is not a tiny MVP, not a smoke-test demo, and not a local toy.

It is one complete, deployable, interview-defensible product.

Smoke tests are acceptance checks, not the product goal.

## Locked Frontend Stack

Use:

- Next.js App Router
- TypeScript
- Tailwind CSS
- shadcn/ui
- react-pdf / PDF.js
- npm

Do not use:

- pnpm
- yarn
- Vite
- Vue
- plain React without Next.js

## Locked Backend Stack

Use:

- Python 3.11
- FastAPI
- Pydantic v2
- SQLAlchemy 2.x
- Alembic
- pytest
- ruff

Do not use:

- Python 3.13 as backend runtime
- Django
- Flask
- LangChain as the main application framework
- LlamaIndex as the main application framework

## Locked Database Stack

Use:

- PostgreSQL 16
- pgvector

Do not use:

- Qdrant
- Milvus
- Weaviate
- Chroma
- Elasticsearch
- Supabase as the main Complete Beta database
- Neon as the main Complete Beta database

## Locked Background Job Stack

Use:

- Redis
- RQ

Do not use:

- Celery
- Dramatiq
- ARQ

## Locked PDF Parsing Stack

Use:

- PyMuPDF

Paper structure extraction must use:

- PyMuPDF page text
- custom section detection heuristics

Do not use in Complete Beta:

- GROBID
- OCR
- formula-level parsing
- figure/chart visual QA

## Locked RAG Stack

Use:

- PostgreSQL full-text search
- pgvector semantic search
- simple score fusion
- metadata filtering
- evidence-pack construction
- citation-required answer generation

Do not use:

- external reranker service
- graph RAG
- multi-paper retrieval
- agentic web search
- external vector database

## Locked LLM Stack

Use:

- OpenAI Responses API through provider abstraction
- GPT-5.5 as default final-answer model
- GPT-5.4-mini as default cheap-task model
- text-embedding-3-small as default embedding model

Required abstractions:

- LLMProvider
- EmbeddingProvider
- MockProvider

Do not call OpenAI SDK directly from:

- routers
- frontend components
- repositories
- database models

## Locked Agent Design

Use:

- controlled PaperReadingAgent
- bounded tool calls
- evidence-first answering

Allowed conceptual tools:

- search_paper
- get_chunk
- get_page_text
- get_section
- get_paper_map
- save_note
- list_notes
- export_notes

Do not implement:

- unbounded autonomous agent
- default web browsing
- complex multi-agent system
- automatic code reproduction
- hidden data-changing actions

## Locked Storage

Use local filesystem storage through Docker volume:

- storage/uploads

Do not use in Complete Beta:

- S3
- R2
- OSS
- MinIO
- cloud object storage

## Locked Deployment Target

Complete Beta deployment target:

- single-machine Docker Compose deployment

The Complete Beta deployment should include:

- frontend
- backend
- PostgreSQL 16
- Redis
- upload storage volume

Do not split the first deploy across:

- Vercel
- Render
- Railway
- Supabase
- Neon
- managed Redis

## Locked Local Environment

Backend environment:

- conda env name: paperpilot-py311
- Python version: 3.11

Frontend environment:

- Node.js 20.x
- npm 10.x

Infrastructure:

- Docker Compose V2 is required before database work starts.

Codex must not create or modify these environments.

## Stop Conditions

Stop if a task requires:

1. Changing Python version.
2. Changing Node package manager.
3. Replacing PostgreSQL.
4. Replacing pgvector.
5. Replacing Redis + RQ.
6. Adding GROBID.
7. Adding OCR.
8. Adding cloud storage.
9. Adding cloud database.
10. Adding external vector database.
11. Adding LangChain or LlamaIndex as the main framework.
12. Weakening citation requirements.
13. Calling LLM directly outside providers.
