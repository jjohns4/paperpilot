# AGENTS.md — PaperPilot Repository Rules

## Project Identity

PaperPilot is a web-based AI reading workspace for academic PDF papers.

It is not a generic PDF chatbot, not a citation manager, not a paper recommender, and not a code reproduction agent.

Fixed core flow:

Upload PDF → parse paper → generate paper map → ask grounded questions → save notes → export Markdown.

The only active target is PaperPilot Complete Beta. Do not plan v1/v2/v3 during implementation.

## Highest Rule

All implementation must follow:

- docs/00_PROJECT_CONSTITUTION.md
- docs/01_PRODUCT_DEFINITION.md
- docs/02_SCOPE_BOUNDARY.md
- docs/03_WORKFLOW_AND_RESPONSIBILITIES.md
- docs/04_ARCHITECTURE_DECISIONS.md
- docs/05_DEFINITION_OF_DONE.md
- docs/ENVIRONMENT_BASELINE.md

If instructions conflict, the project constitution wins.

## Fixed Tech Direction

Frontend:
- Next.js
- TypeScript
- Tailwind CSS
- shadcn/ui eventually
- PDF viewer eventually

Backend:
- FastAPI
- Python
- Pydantic
- SQLAlchemy

Database:
- PostgreSQL
- pgvector

Worker:
- Redis plus Celery or RQ

PDF parsing:
- PyMuPDF first
- GROBID optional only if justified later

LLM:
- Provider abstraction required
- OpenAI provider first
- Mock provider for tests
- No direct model SDK calls from routers or UI components

RAG:
- Evidence-first retrieval
- Page-aware chunks
- Section-aware metadata when possible
- Citation-required answers
- Unsupported-answer fallback required

Agent:
- Controlled PaperReadingAgent
- Bounded tool calls
- No default web browsing
- No unbounded autonomy

## Non-Negotiable Rules

1. Do not expand product scope.
2. Do not turn PaperPilot into a generic chatbot.
3. Do not change the tech stack without explicit human approval.
4. Do not install dependencies without approval.
5. Do not modify global Python, Node, npm, Docker, or conda settings.
6. Do not run sudo commands.
7. Do not hardcode secrets.
8. Do not call LLM providers directly from routers.
9. Do not remove tests to make code pass.
10. Do not fake parser, RAG, LLM, or agent quality.
11. Paper-specific answers must include citations.
12. If evidence is insufficient, say so clearly.
13. Keep changes small and scoped.
14. Report changed files, commands run, untested parts, and risks.

## Responsibility Split

Human owns:
- Ubuntu environment
- Python / Node version choice
- dependency installation approval
- API keys
- database credentials
- cloud accounts
- deployment decisions
- final product decisions

ChatGPT owns:
- product architecture
- scope control
- Codex task design
- review criteria
- interview defensibility

Codex owns:
- reading docs
- implementing explicit tasks
- editing files
- running approved checks
- reporting changes and risks

Codex is not the product manager and must not decide product scope.

## Required Codex Behavior

Before coding:
1. Read relevant docs.
2. State intended change.
3. List files expected to change.
4. State assumptions.
5. Stop if environment or dependency changes are needed.

After coding:
1. List changed files.
2. List commands run.
3. Report test or smoke result.
4. Report what was not tested.
5. Report risks.
6. Wait for review before continuing.
