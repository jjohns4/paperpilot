# Frontend Stage 1B

This directory now contains the first real frontend product slice for PaperPilot:

- a private beta access token gate
- a real paper upload flow against the backend
- a real paper library loaded from `/api/papers`
- a workspace-first layout with center PDF placeholder and right-side reading tabs

This is Stage 1B, not Complete Beta. It supports protected upload and library behavior only. It does not yet implement PDF rendering, parsing, grounded QA, notes persistence, or export.

## Local Setup

Dependency installation is human-owned and must be approved before execution.

Install dependencies manually:

```bash
cd frontend
npm install
```

Backend must already be running for the app to work correctly.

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

Stage 1B also requires entering the private beta access token in the browser.
The token is stored in localStorage for beta convenience; this is not full authentication.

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
