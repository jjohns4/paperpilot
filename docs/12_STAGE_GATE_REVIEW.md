# PaperPilot Stage Gate Review

## 1. Current Product Identity

PaperPilot is now a fixed-viewport, three-column Chinese paper reading workspace for academic PDFs.

It is not a generic PDF chat demo.

It is not a backend debug panel.

It is a product workspace with:

- left paper library
- center reading workspace
- right AI reading assistant

## 2. Current Working Flow

The current user flow is:

1. Upload PDF.
2. Parse / chunk / index.
3. Prepare AI search.
4. Generate Paper Map.
5. Ask grounded questions.
6. Keep QA history per paper.
7. Inspect citations and source evidence.
8. Delete papers when needed.
9. Reopen the same paper after refresh and continue reading.

Planned later stages:

10. Notes.
11. Markdown export.
12. Bounded agent workflows.

## 3. Completed So Far

| Capability | Status | Evidence | Caveat |
| --- | --- | --- | --- |
| Repo / workflow / docs / skills foundation | complete | `AGENTS.md`, `docs/00_PROJECT_CONSTITUTION.md` through `docs/13_UI_WORKSPACE_BLUEPRINT.md`, `.agents/skills/*/SKILL.md` | Governance exists, but governance is not product completeness. |
| Backend FastAPI foundation | complete | `backend/app/main.py`, `backend/app/core/config.py`, `backend/app/api/routes/health.py` | This proves bounded backend structure, not final product completeness. |
| Postgres / pgvector + Redis / RQ local infrastructure | complete | `docker-compose.yml`, `backend/alembic.ini`, `backend/alembic/versions/*`, `backend/app/workers/queue.py` | Infrastructure exists, but full deployment polish still matters. |
| Protected upload | complete | `backend/app/api/routes/papers.py`, `backend/app/services/paper_service.py`, `backend/app/api/deps.py` | Real upload exists, but upload alone is not the product. |
| Parsing worker | complete | `backend/app/parsers/pdf_parser.py`, `backend/app/services/parsing_service.py`, `backend/app/workers/parse_jobs.py` | Parsing is real PyMuPDF-based parsing. |
| Pages / chunks APIs | complete | `backend/app/api/routes/papers.py`, `backend/app/repositories/paper_content_repository.py`, `backend/app/models/paper_page.py`, `backend/app/models/paper_chunk.py` | This is content foundation, not the full reading workspace by itself. |
| Embedding persistence | complete | `backend/app/providers/embedding_provider.py`, `backend/app/services/embedding_service.py`, `backend/app/models/paper_chunk.py`, `backend/app/models/paper.py` | Embeddings are persisted with provenance. |
| Hybrid / vector / lexical retrieval | complete | `backend/app/repositories/retrieval_repository.py`, `backend/app/services/retrieval_service.py`, `backend/app/api/routes/papers.py` | Retrieval exists, but retrieval quality still depends on real evaluation. |
| Citation-grounded QA backend | complete | `backend/app/providers/qa_provider.py`, `backend/app/services/qa_service.py`, `backend/app/rag/qa_prompting.py`, `backend/app/api/routes/papers.py` | QA is grounded and citation-aware. |
| QA history persistence | complete | `backend/app/models/paper_qa_interaction.py`, `backend/app/services/qa_history_service.py`, `backend/app/api/routes/papers.py` | Question history now persists per paper. |
| Paper Map backend | complete | `backend/app/services/paper_map_service.py`, `backend/app/providers/paper_map_provider.py` | Paper Map exists as a reading guide, not a debug trace. |
| Frontend fixed workspace shell | complete | `frontend/src/app/page.tsx`, `frontend/src/components/AppShell.tsx`, `frontend/src/components/LibrarySidebar.tsx`, `frontend/src/components/PaperWorkspace.tsx`, `frontend/src/components/RightWorkspaceTabs.tsx` | The UI is now a workspace, not a raw parse panel. |
| Frontend Ask connected to real QA | complete | `frontend/src/components/AskPanel.tsx`, `frontend/src/lib/api.ts`, `frontend/src/lib/types.ts` | Real backend QA is wired, with persistent history. |
| Frontend source inspection | complete | `frontend/src/components/SourceInspector.tsx`, `frontend/src/components/CitationList.tsx` | Citation review is visible to users. |

## 4. Important Caveats / Do Not Claim Yet

- Notes are still a later extension unless explicitly implemented in the current branch.
- Markdown export is still a later extension unless explicitly implemented in the current branch.
- Bounded agent workflows are still a later extension and must remain controlled.
- Evaluation tooling exists, but real metrics require real papers and human-curated question sets.
- Mock-backed correctness and offline tests do not prove real provider quality by themselves.
- The product is a reading workspace first, not a generic RAG chat application.

## 5. Gaps Against the Full Product Vision

| Gap | Why it matters | Stage |
| --- | --- | --- |
| Notes | Makes the reading workflow reusable. | Later |
| Markdown export | Makes the reading workflow portable. | Later |
| Bounded agent workflows | Enables multi-step reading assistance. | Later |
| Real evaluation report | Provides resume-grade metrics. | Later |
| Final deployment polish | Makes private beta shareable without extra explanation. | Later |

## 6. Stage Gate Rule

Use this review to decide whether the next task improves the current reading workspace or merely adds surface area.

If the task pushes PaperPilot toward a generic chatbot or a mock demo, stop and revise the scope.
