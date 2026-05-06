# Backend Rules

This directory is reserved for the PaperPilot backend implementation.

Locked stack:

- Python 3.11
- FastAPI
- Pydantic v2
- SQLAlchemy 2.x
- Alembic
- PostgreSQL 16 + pgvector
- Redis + RQ
- PyMuPDF

Required architecture:

- `api`
- `core`
- `schemas`
- `services`
- `repositories`
- `models`
- `providers`
- `parsers`
- `rag`
- `workers`

Hard rules:

1. Keep the backend layered.
2. Routers handle HTTP only.
3. Services contain business logic.
4. Repositories handle database access.
5. Providers call LLM and embedding APIs.
6. Parsers handle PDF extraction.
7. RAG modules handle chunking, retrieval, evidence, and grounding.
8. Workers handle long-running jobs.
9. Routers must not call LLM providers directly.
10. Do not install dependencies without approval.
11. Do not change Python version or environment setup.

Governing docs:

- `AGENTS.md`
- `docs/00_PROJECT_CONSTITUTION.md`
- `docs/07_TECH_STACK_LOCK.md`
- `docs/08_COMPLETE_BETA_BAR.md`
- `docs/03_WORKFLOW_AND_RESPONSIBILITIES.md`
- `docs/04_ARCHITECTURE_DECISIONS.md`
- `docs/ENVIRONMENT_BASELINE.md`
