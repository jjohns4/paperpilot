# Frontend Stage 4B

This directory now contains the parsing-aware, embedding-aware, QA-aware, and Paper Map-aware frontend workspace for PaperPilot:

- a private beta access token gate
- a real paper upload flow against the backend
- a real paper library loaded from `/api/papers`
- selected-paper parsing status polling
- selected-paper embedding status polling
- pages and chunks preview from protected parsing APIs
- a real UI trigger for `POST /api/papers/{paper_id}/embeddings`
- a real Ask tab calling `/api/papers/{paper_id}/qa/ask`
- a real Paper Map tab calling:
  - `GET /api/papers/{paper_id}/paper-map`
  - `POST /api/papers/{paper_id}/paper-map/generate`
- a componentized workspace-first layout with center PDF placeholder and right-side reading tabs

Stage 4B keeps the existing protected upload, parsing status, pages preview, chunks preview, embedding trigger, and grounded QA behavior, and adds a real frontend Paper Map tab. It renders structured sections, citations, and retrieval trace from the backend. It still does not implement notes, export, PDF rendering, streaming, or Agent workflow.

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
Grounded QA and Paper Map both require the selected paper to be parsed and embedded. The frontend now lets the user trigger embeddings and Paper Map generation from the UI instead of using curl.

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

Stage 3E also requires entering the private beta access token in the browser.
The token is stored in localStorage for beta convenience; this is not full authentication.

## Stage 4B local smoke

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
6. Open the `Ask` tab and confirm it explains that AI search is not ready yet.
7. Click `Generate embeddings`.
8. Confirm the selected paper moves into an AI preparation state and eventually reaches `AI ready`.
9. Open the `Paper Map` tab and confirm it either loads a stored Paper Map or offers `Generate Paper Map`.
10. Generate the Paper Map and confirm the UI renders structured sections, citations, and retrieval trace from the backend.
11. Open the `Ask` tab and confirm the response shows answer text, citations, and evidence chunks from the backend.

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
