# Frontend Stage 2C

This directory now contains the parsing-aware frontend workspace for PaperPilot:

- a private beta access token gate
- a real paper upload flow against the backend
- a real paper library loaded from `/api/papers`
- selected-paper parsing status polling
- pages and chunks preview from protected parsing APIs
- a componentized workspace-first layout with center PDF placeholder and right-side reading tabs

Stage 2C is a UI structure and usability cleanup pass, not a new backend or RAG feature stage. It keeps the existing protected upload, parsing status, pages preview, and chunks preview behavior. It does not yet implement PDF rendering, retrieval, grounded QA, Paper Map generation, notes persistence, or export.

## Local Setup

Dependency installation is human-owned and must be approved before execution.

Install dependencies manually:

```bash
cd frontend
npm install
```

Backend must already be running for the app to work correctly.
The backend worker must also be running for parsing to complete successfully.
Pages and chunks preview only appear after the worker finishes parsing the selected paper.

Frontend API base URL is configured through `NEXT_PUBLIC_API_BASE_URL`.
For local development the default is:

```bash
NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000
```

Run the local frontend:

```bash
cd frontend
npm run dev
```

Stage 2C also requires entering the private beta access token in the browser.
The token is stored in localStorage for beta convenience; this is not full authentication.

## Stage 2C local smoke

Run the backend, Redis, Postgres, and the RQ worker first, then run the frontend:

```bash
cd frontend
npm run dev
```

In the browser:

1. Enter the private beta access token.
2. Upload a `.pdf`.
3. Confirm the uploaded paper shows `parsing`.
4. Wait for the selected paper to reach `ready`.
5. Confirm page previews and chunk previews appear in the center panel.

## Governing Docs

- `AGENTS.md`
- `docs/00_PROJECT_CONSTITUTION.md`
- `docs/07_TECH_STACK_LOCK.md`
- `docs/08_COMPLETE_BETA_BAR.md`
- `docs/01_PRODUCT_DEFINITION.md`
- `docs/02_SCOPE_BOUNDARY.md`
- `docs/03_WORKFLOW_AND_RESPONSIBILITIES.md`
- `docs/04_ARCHITECTURE_DECISIONS.md`
- `docs/05_DEFINITION_OF_DONE.md`
- `docs/ENVIRONMENT_BASELINE.md`
