---
name: backend-implementation
description: Use for FastAPI backend, APIs, services, repositories, models, providers, parsers, RAG, and workers.
---

# Backend Implementation Skill

## When to Use

Use for backend implementation tasks.

## Goal

Keep backend code layered, testable, and product-aligned.

## Required Architecture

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

## Hard Rules

1. Routers handle HTTP only.
2. Services hold business logic.
3. Repositories access database.
4. Providers call LLM or embedding APIs.
5. Parsers extract PDF content.
6. RAG modules handle chunking, retrieval, evidence, and grounded answering.
7. Workers handle long-running tasks.
8. Do not call LLM SDKs directly from routers.
9. Do not mix ORM models with API schemas.
10. Do not hardcode secrets.

## Output Format

- Changed files:
- Commands run:
- Smoke result:
- Not tested:
- Risks:
