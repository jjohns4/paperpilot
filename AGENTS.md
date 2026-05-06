# AGENTS.md — PaperPilot Repository Rules

## Project Identity

PaperPilot is a web-based AI reading workspace for academic PDF papers.

It is not a generic PDF chatbot, not a citation manager, not a paper recommender, and not a code reproduction agent.

Fixed core flow:

Upload PDF → parse paper → generate paper map → ask grounded questions → save notes → export Markdown.

The only active target is PaperPilot Complete Beta.

Do not plan v1/v2/v3 during implementation.

## Highest-Priority Documents

Read these before implementation tasks:

1. docs/00_PROJECT_CONSTITUTION.md
2. docs/07_TECH_STACK_LOCK.md
3. docs/08_COMPLETE_BETA_BAR.md
4. docs/09_UI_PRODUCT_STANDARD.md
5. docs/10_EXTERNAL_USE_AND_DEPLOYMENT.md
4. docs/01_PRODUCT_DEFINITION.md
5. docs/02_SCOPE_BOUNDARY.md
6. docs/03_WORKFLOW_AND_RESPONSIBILITIES.md
7. docs/04_ARCHITECTURE_DECISIONS.md
8. docs/05_DEFINITION_OF_DONE.md
9. docs/ENVIRONMENT_BASELINE.md

If instructions conflict:

1. Project Constitution wins.
2. Tech Stack Lock wins for technology decisions.
3. Complete Beta Bar wins for product completeness.
4. Scope Boundary wins for feature scope.

## Non-Negotiable Product Rules

1. Do not expand product scope.
2. Do not shrink the product into a smoke demo.
3. Do not turn PaperPilot into a generic chatbot.
4. Do not skip paper map, citations, notes, export, database, or deployability.
5. Do not create vague future-version plans to avoid current completeness.
6. Do not add buzzword frameworks without product need.

## Locked Tech Stack

Frontend:

- Next.js App Router
- TypeScript
- Tailwind CSS
- shadcn/ui
- react-pdf / PDF.js
- npm

Backend:

- Python 3.11
- FastAPI
- Pydantic v2
- SQLAlchemy 2.x
- Alembic
- pytest
- ruff

Database:

- PostgreSQL 16
- pgvector

Worker:

- Redis
- RQ

PDF parsing:

- PyMuPDF
- custom section detection heuristics

LLM:

- OpenAI Responses API through provider abstraction
- GPT-5.5 default final-answer model
- GPT-5.4-mini default cheap-task model
- text-embedding-3-small default embedding model

Deployment:

- single-machine Docker Compose deployment
- frontend + backend + postgres + redis + storage volume

## Forbidden Technology Changes

Do not add or switch to:

- pnpm
- yarn
- Vite
- Django
- Flask
- Celery
- GROBID
- OCR
- S3 / R2 / cloud object storage
- Supabase / Neon as main database
- external vector database
- LangChain or LlamaIndex as main application framework
- complex multi-agent framework
- cloud-split deployment as Complete Beta mainline

## Environment Rules

Codex must not:

1. Run sudo commands.
2. Install system packages.
3. Modify global Python.
4. Modify global Node.
5. Modify conda base.
6. Create, delete, or modify conda environments.
7. Install backend dependencies without approval.
8. Install frontend dependencies without approval.
9. Assume Docker Compose is available until human confirms it.
10. Add secrets or API keys.

Locked environment:

- backend conda env: paperpilot-py311
- backend Python: 3.11
- frontend Node: 20.x
- frontend npm: 10.x
- infrastructure: Docker Compose V2

## Required Architecture Rules

Backend:

1. Routers handle HTTP only.
2. Services contain business logic.
3. Repositories access database.
4. Providers call LLM or embedding APIs.
5. Parsers extract PDF content.
6. RAG modules handle chunking, retrieval, evidence, and grounded answering.
7. Workers handle long-running jobs.
8. Routers must not call LLM providers directly.
9. ORM models and API schemas must be separate.

Frontend:

1. Build a reading workspace, not a generic chat page.
2. Main workspace should have PDF area and AI panel.
3. Required tabs: Paper Map, Ask, Read, Notes.
4. Show empty, uploading, parsing, ready, asking, and error states.
5. AI answers must display citations when implemented.
6. Frontend must not call LLM providers directly.

RAG:

1. Preserve paper_id, chunk_id, page_start, page_end, section, text, and embedding_model.
2. Answers must include citations.
3. Unsupported claims must be rejected.
4. If evidence is insufficient, answer:
   The paper does not provide enough evidence for that answer.

Agent:

1. Use controlled PaperReadingAgent.
2. Keep tool calls bounded.
3. No default web browsing.
4. No hidden data-changing actions.
5. No unsupported conclusions.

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

Codex is not the product manager.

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


## UI and External Use Rules

Frontend work must follow:

- docs/09_UI_PRODUCT_STANDARD.md

Deployment and external-use work must follow:

- docs/10_EXTERNAL_USE_AND_DEPLOYMENT.md

PaperPilot must not remain a local-only tool.

PaperPilot Complete Beta must be shareable as a private beta web product through single-machine Docker Compose deployment.

The final UI must be a usable reading workspace, not a rough landing page or generic chat shell.
