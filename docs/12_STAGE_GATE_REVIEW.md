# PaperPilot Stage Gate Review

## 1. Current Product Identity

PaperPilot is a RAG-first, bounded-agent AI literature reading assistant for academic PDFs.

It is not a generic PDF chat demo.

It is not yet a completed autonomous research agent.

It still needs to become a usable full product, not only a strong backend/API foundation.

## 2. Original Complete Beta Flow

The intended Complete Beta flow remains:

1. Upload PDF.
2. Parse / chunk / index.
3. Ask grounded questions with citations.
4. Generate Paper Map / bounded reading agent output.
5. Create notes.
6. Export Markdown reading report.
7. Provide external-use documentation and deployable setup.
8. Provide a real evaluation report.

## 3. Completed So Far

| Capability | Status | Evidence | Caveat |
| --- | --- | --- | --- |
| Repo / workflow / docs / skills foundation | complete | `AGENTS.md`, `docs/00_PROJECT_CONSTITUTION.md` through `docs/11_EVALUATION_AND_METRICS.md`, `.agents/skills/*/SKILL.md` | Strong governance exists, but governance is not product completeness. |
| Backend FastAPI foundation | complete | `backend/app/main.py`, `backend/app/core/config.py`, `backend/app/api/routes/health.py` | This proves bounded backend structure, not Complete Beta. |
| Postgres / pgvector + Redis / RQ local infrastructure | partial | `docker-compose.yml`, `backend/alembic.ini`, `backend/alembic/versions/*`, `backend/app/workers/queue.py` | Local infra exists, but Compose currently covers infra services only, not full frontend/backend container deployment. |
| Protected upload | complete | `backend/app/api/routes/papers.py`, `backend/app/services/paper_service.py`, `backend/app/api/deps.py` | Real upload exists, but upload alone is not the product. |
| Parsing worker | complete | `backend/app/parsers/pdf_parser.py`, `backend/app/services/parsing_service.py`, `backend/app/workers/parse_jobs.py` | Parsing is real PyMuPDF-based parsing, but no Paper Map or reading modes yet. |
| Pages / chunks APIs | complete | `backend/app/api/routes/papers.py`, `backend/app/repositories/paper_content_repository.py`, `backend/app/models/paper_page.py`, `backend/app/models/paper_chunk.py` | Pages/chunks are inspectable, but this is still content foundation rather than full reading workflow completeness. |
| Embedding persistence | complete | `backend/app/providers/embedding_provider.py`, `backend/app/services/embedding_service.py`, `backend/app/models/paper_chunk.py`, `backend/app/models/paper.py` | Embeddings are persisted, but retrieval quality is not yet validated by real quantitative results. |
| Hybrid / vector / lexical retrieval | complete | `backend/app/repositories/retrieval_repository.py`, `backend/app/services/retrieval_service.py`, `backend/app/api/routes/papers.py` | Retrieval exists, but this is evidence retrieval only, not answer quality proof. |
| Retrieval eval tooling entry | entry-only | `backend/scripts/eval_retrieval.py`, `eval/retrieval_questions.example.json`, `backend/tests/test_eval_retrieval.py` | Tooling exists, but no committed real paper/question evaluation report exists yet. |
| Citation-grounded QA backend | complete | `backend/app/providers/qa_provider.py`, `backend/app/services/qa_service.py`, `backend/app/rag/qa_prompting.py`, `backend/app/api/routes/papers.py` | QA path is grounded and citation-aware, but live provider behavior is not the same as complete product validation. |
| Frontend upload / library / workspace shell | partial | `frontend/src/app/page.tsx`, `frontend/src/components/AppShell.tsx`, `frontend/src/components/LibrarySidebar.tsx`, `frontend/src/components/PaperWorkspace.tsx` | Real workflow exists, but the center reading surface is still a PDF placeholder rather than true PDF rendering. |
| Frontend pages / chunks preview | complete | `frontend/src/components/PagesPreview.tsx`, `frontend/src/components/ChunksPreview.tsx`, `frontend/src/components/PaperWorkspace.tsx` | Good evidence/debug surface exists, but it is not a finished reader experience. |
| Frontend Ask panel connected to real QA | complete | `frontend/src/components/RightWorkspaceTabs.tsx`, `frontend/src/lib/api.ts`, `frontend/src/lib/types.ts` | Real backend QA is wired, but this does not prove final product polish or external beta readiness. |
| Frontend embedding trigger UX | complete | `frontend/src/app/page.tsx`, `frontend/src/components/RightWorkspaceTabs.tsx`, `frontend/src/lib/api.ts` | Real trigger exists, but full product closure still requires Paper Map, notes, export, and deployment hardening. |

## 4. Important Caveats / Do Not Claim Yet

- Eval-lite is only an evaluation entry / tooling path, not real quantitative evaluation.
- Synthetic smoke metrics are not resume metrics.
- The OpenAI live embedding / QA provider paths exist in `backend/app/providers/embedding_provider.py` and `backend/app/providers/qa_provider.py`, but they are not the same as product-validated live provider quality unless a human has manually validated them.
- The current system is RAG QA plus product workflow foundation, not yet a full bounded reading agent.
- Paper Map is not implemented yet.
- Notes are not implemented yet.
- Markdown Export is not implemented yet.
- External-user deployment hardening is not complete.
- UI polish is improved, but it is not final product polish.
- The root `README.md` still contains stale early-stage status text and should not be treated as the authoritative current-state summary.

## 5. Gaps Against Complete Beta

| Gap | Why it matters for product | Why it matters for resume/interview | Required stage |
| --- | --- | --- | --- |
| Real PDF reader / reading workspace surface | Complete Beta requires a real reading tool, not only pages/chunks previews and a placeholder PDF area. | Without it, the product still looks partly like a technical demo rather than a usable reading workspace. | Stage 6 |
| Paper Map / bounded reading agent | Paper Map is part of the fixed flow and is the missing structured understanding layer between parsing and QA. | This is the clearest missing claim against the intended bounded-agent identity. | Stage 4A, 4B, 4C |
| Notes | Notes are part of the fixed workflow and required for reusable reading output. | Without notes, the product cannot yet claim end-to-end study workflow support. | Stage 5A |
| Markdown Export | Export closes the reading workflow and makes notes reusable outside the app. | Without export, the product cannot claim full reading-report workflow completion. | Stage 5B |
| Real evaluation report | Tooling is not enough; Complete Beta needs real evaluation artifacts. | Resume/interview metrics require real papers, questions, and outputs. | Stage Real-Eval |
| External-use hardening | Current repo does not yet provide a full private-beta deployment path with frontend/backend containers and operator guidance. | Without it, the product is not yet honestly deployable/shareable at the documented bar. | Stage 6 |
| Final product polish | UI/product standards require a tool-quality workflow, not only functioning slices. | Final polish affects demo quality and credibility. | Stage 6 |
| Real provider validation | Mock-backed correctness and offline tests do not prove real provider behavior. | Claims about grounded QA quality should be backed by real provider smoke and review. | Stage 6 plus Stage Real-Eval |
| Deployment / README demo flow | Current docs are split and partially stale; the main repo README does not yet present the real current state cleanly. | Interviewers and reviewers judge maturity partly from README clarity and demo reproducibility. | Stage 6 |

## 6. Fixed Next Stage Order

### Stage 4A — Paper Map / Bounded Reading Agent backend

- Generate structured paper map from parsed chunks, retrieval, and QA/provider logic.
- Sections should include: one-sentence summary, research problem, contributions, method pipeline, experiments, limitations, suggested reading path.
- Every claim should tie to citation/evidence where possible.
- No frontend work in 4A.

### Stage 4B — Paper Map frontend integration

- Add a real Paper Map tab.
- Render structured output clearly.
- No fake map data.

### Stage 4C — Paper Map UX polish

- Make Paper Map readable and product-like.
- Keep evidence/citations expandable but not overwhelming.

### Stage 5A — Notes foundation

- Allow users to save useful QA / Paper Map items as reading notes.

### Stage 5B — Markdown Export

- Export notes, Paper Map, and selected QA into a Markdown reading report.

### Stage 6 — Product Beta Polish / External-use hardening

- UI consistency.
- Empty / error / loading state polish.
- README demo flow cleanup.
- Provider setup clarity.
- Local deployment instructions.
- Private-beta user path hardening.
- Real PDF reader completion if still outstanding.

### Stage Real-Eval — Real quantitative evaluation

- Use real papers.
- Use human-written questions.
- Use `gold_pages` and optional `gold_chunk_indices`.
- Produce retrieval metrics report.
- Optionally add QA groundedness checks.
- Produce `EVALUATION_REPORT.md`.
- Only this stage may produce resume-grade numbers.

## 7. Resume Claim Boundaries

What can be claimed now:

- Built a RAG pipeline covering parsing, chunking, embeddings, hybrid retrieval, and citation-grounded QA.
- Built evaluation tooling entry for retrieval metrics.
- Built a frontend workflow for upload, parsing status, embedding trigger, and Ask with citations.

What cannot be claimed yet:

- Complete autonomous agent.
- Paper Map implemented.
- Real quantitative improvement.
- Hallucination reduction percentage.
- Production deployment.
- Full external beta.

## 8. Stage 4 Entry Criteria

Before Stage 4A begins:

1. Stage 3E is committed.
2. Working tree is clean.
3. Current QA flow has been manually smoke-tested at least once.
4. `docs/12_STAGE_GATE_REVIEW.md` has been reviewed by a human.
5. There is explicit agreement that Stage 4A means bounded reading-agent / Paper Map backend, not a free-form autonomous agent.

## 9. Stage 4A Non-goals

- No LangGraph, MCP, or LangChain unless a natural need appears later and is explicitly approved.
- No autonomous web browsing.
- No unlimited tool loop.
- No fabricated citations.
- No Notes or Export in 4A.
- No frontend in 4A.
- No real evaluation metrics in 4A.
