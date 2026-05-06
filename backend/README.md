# Backend Parsing Foundation

This directory now contains the protected backend upload and parsing foundation:

- backend package metadata
- environment-backed settings
- public health route
- protected paper upload, list, detail, pages, and chunks APIs
- SQLAlchemy paper, page, and chunk persistence
- Alembic migrations for parsed paper storage
- Redis/RQ background parsing integration

Stage 2A implements PDF parsing, pages, chunks, and the background worker only.
It does not implement embeddings, retrieval, LLM QA, Paper Map, Agent behavior, notes, or export.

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

Run the parsing worker:

```bash
cd backend
rq worker --url redis://localhost:6379/0 paperpilot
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

Check paper status:

```bash
curl http://127.0.0.1:8000/api/papers \
  -H "X-PaperPilot-Access-Token: change-me-local-beta-token"
```

List parsed pages:

```bash
curl http://127.0.0.1:8000/api/papers/<paper_id>/pages \
  -H "X-PaperPilot-Access-Token: change-me-local-beta-token"
```

List parsed chunks:

```bash
curl http://127.0.0.1:8000/api/papers/<paper_id>/chunks \
  -H "X-PaperPilot-Access-Token: change-me-local-beta-token"
```

Run lightweight parsing metrics on local sample PDFs:

```bash
mkdir -p ../eval/sample_papers
python scripts/eval_parsing.py --input-dir ../eval/sample_papers --output ../eval/results/parsing_metrics.json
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
