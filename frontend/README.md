# Frontend Stage 4C-4

This directory now contains the Stage 4C-4 Chinese product UI cleanup for PaperPilot.

The frontend preserves the existing real API-backed flows:

- private beta token gate
- protected PDF upload
- paper library refresh and selection
- selected-paper parsing polling
- selected-paper embedding trigger and polling
- page and passage preview loading
- Ask against `/api/papers/{paper_id}/qa/ask`
- Paper Map load and generation against:
  - `GET /api/papers/{paper_id}/paper-map`
  - `POST /api/papers/{paper_id}/paper-map/generate`
- stale request and selected-paper guards

Stage 4C-4 keeps the existing real workflow and further cleans up the workspace UI:

- compact top bar with current paper context
- Chinese primary product copy
- lighter left library/upload sidebar
- quieter no-paper state
- flatter workspace styling with fewer nested cards
- Ask and Paper Map shown only when AI search is ready
- internal retrieval and debug details hidden behind collapsed sections

It preserves all real API functionality. No Notes, Markdown Export, PDF.js rendering, streaming, or evaluation metrics were added in this stage.

## Local Setup

Dependency installation is human-owned and must be approved before execution.

Install dependencies manually:

```bash
cd frontend
npm install
```

Backend must already be running for the app to work correctly.
The backend worker must also be running for parsing to complete successfully.
Pages and passages preview only appear after the worker finishes preparing the selected paper.
Grounded QA and Paper Map both require the selected paper to be parsed and embedded.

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

The app stores the private beta token in localStorage for beta convenience.
This is not full authentication.

## Manual Smoke

With the backend, worker, Redis, and Postgres already running:

```bash
cd frontend
npm run dev
```

In the browser:

1. Enter the private beta access token.
2. Upload a `.pdf`.
3. Confirm the uploaded paper shows a preparing state in the library and center workspace.
4. Wait for the selected paper to reach `Ready`.
5. Confirm page preview and passage preview appear in the center workspace.
6. Before AI search is ready, confirm the right panel shows one focused readiness state instead of full Ask and Paper Map controls.
7. Click `准备 AI 检索`.
8. Confirm the paper moves into an AI preparation state and eventually reaches `AI 就绪`.
9. Confirm the `提问` tab shows the question input as the primary action and keeps `高级设置` collapsed by default.
10. Ask a question and confirm the answer, sources, and collapsed evidence details render in Chinese UI.
11. Open `论文地图` and confirm it either loads a stored map or offers one clean `生成论文地图` action.
12. Generate the Paper Map and confirm the summary, guide sections, sources, and collapsed grounding details render.

## Governing Docs

- `AGENTS.md`
- `docs/00_PROJECT_CONSTITUTION.md`
- `docs/07_TECH_STACK_LOCK.md`
- `docs/08_COMPLETE_BETA_BAR.md`
- `docs/09_UI_PRODUCT_STANDARD.md`
- `docs/12_STAGE_GATE_REVIEW.md`
- `docs/13_UI_WORKSPACE_BLUEPRINT.md`
