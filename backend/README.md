# Backend Foundation

This directory contains the minimal PaperPilot backend foundation:

- backend package metadata
- layered application package structure
- environment-backed settings placeholders
- a single health route

This is only backend foundation work. It is not the product itself and does not implement upload, parsing, RAG, agent behavior, database models, notes, export, or provider calls.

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

Run the backend locally:

```bash
cd backend
uvicorn app.main:app --reload
```

Test the health endpoint:

```bash
curl http://127.0.0.1:8000/api/health
```

Expected response:

```json
{"status":"ok","service":"paperpilot-backend"}
```

## Governing Docs

- `AGENTS.md`
- `docs/00_PROJECT_CONSTITUTION.md`
- `docs/07_TECH_STACK_LOCK.md`
- `docs/08_COMPLETE_BETA_BAR.md`
- `docs/03_WORKFLOW_AND_RESPONSIBILITIES.md`
- `docs/04_ARCHITECTURE_DECISIONS.md`
- `docs/05_DEFINITION_OF_DONE.md`
- `docs/ENVIRONMENT_BASELINE.md`
