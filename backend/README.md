# Backend Upload Foundation

This directory now contains the first protected backend product slice:

- backend package metadata
- environment-backed settings
- public health route
- protected paper upload, list, and detail APIs
- SQLAlchemy paper model and session foundation
- Alembic migration foundation for the `papers` table

This implements protected upload foundation only. It is not PDF parsing, RAG, Agent behavior, notes, or export yet.

## Local Setup

Activate the locked backend environment:

```bash
conda activate paperpilot-py311
```

Install dependencies manually after approval:

```bash
cd backend
pip install -e .
```

Start local infrastructure:

```bash
docker compose up -d postgres redis
```

Run the initial migration:

```bash
cd backend
alembic upgrade head
```

Run the backend locally:

```bash
cd backend
uvicorn app.main:app --reload
```

Test the public health endpoint:

```bash
curl http://127.0.0.1:8000/api/health
```

Expected response:

```json
{"status":"ok","service":"paperpilot-backend"}
```

Upload a protected paper with the beta access token:

```bash
curl -X POST http://127.0.0.1:8000/api/papers/upload \
  -H "X-PaperPilot-Access-Token: change-me-local-beta-token" \
  -F "file=@/absolute/path/to/paper.pdf"
```

List uploaded papers:

```bash
curl http://127.0.0.1:8000/api/papers \
  -H "X-PaperPilot-Access-Token: change-me-local-beta-token"
```

## Governing Docs

- `AGENTS.md`
- `docs/00_PROJECT_CONSTITUTION.md`
- `docs/07_TECH_STACK_LOCK.md`
- `docs/08_COMPLETE_BETA_BAR.md`
- `docs/09_UI_PRODUCT_STANDARD.md`
- `docs/10_EXTERNAL_USE_AND_DEPLOYMENT.md`
- `docs/01_PRODUCT_DEFINITION.md`
- `docs/02_SCOPE_BOUNDARY.md`
- `docs/03_WORKFLOW_AND_RESPONSIBILITIES.md`
- `docs/04_ARCHITECTURE_DECISIONS.md`
- `docs/05_DEFINITION_OF_DONE.md`
- `docs/ENVIRONMENT_BASELINE.md`
