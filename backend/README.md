# Backend Paper Map Foundation

This directory now contains the protected backend upload, parsing, embedding, retrieval, grounded QA, bounded Paper Map foundation, and protected paper deletion flow:

- backend package metadata
- environment-backed settings
- public health route
- protected paper upload, list, detail, pages, and chunks APIs
- protected paper deletion API
- SQLAlchemy paper, page, and chunk persistence
- Alembic migrations for parsed paper storage
- Redis/RQ background parsing integration
- embedding provider abstraction and pgvector persistence
- hybrid retrieval over embedded paper chunks
- citation-grounded QA over retrieved chunks
- bounded Paper Map generation with fixed retrieval tasks, citation filtering, persistence, and Chinese reading-guide output

Stage 4E-1 adds product-correct deletion plus Chinese default QA and Paper Map outputs. It remains a bounded reading-agent workflow with fixed retrieval steps and citation constraints, not a free-form autonomous agent. This stage is backend-only and does not change frontend code.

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

Delete a paper and its related parsed content, Paper Map record, and upload directory:

```bash
curl -X DELETE http://127.0.0.1:8000/api/papers/<paper_id> \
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

Queue embeddings for a ready paper:

```bash
curl -X POST http://127.0.0.1:8000/api/papers/<paper_id>/embeddings \
  -H "X-PaperPilot-Access-Token: change-me-local-beta-token"
```

Search retrieval evidence after embeddings are ready:

```bash
curl -X POST http://127.0.0.1:8000/api/papers/<paper_id>/retrieval/search \
  -H "Content-Type: application/json" \
  -H "X-PaperPilot-Access-Token: change-me-local-beta-token" \
  -d '{"query":"What method is used?","top_k":5,"mode":"hybrid"}'
```

Ask a grounded question after retrieval is ready:

```bash
curl -X POST http://127.0.0.1:8000/api/papers/<paper_id>/qa/ask \
  -H "Content-Type: application/json" \
  -H "X-PaperPilot-Access-Token: change-me-local-beta-token" \
  -d '{"query":"What method is used?","top_k":5,"retrieval_mode":"hybrid"}'
```

QA output policy:

- Product-facing answers default to Chinese.
- Citations remain grounded to retrieved evidence only.
- If evidence is insufficient, the backend returns:
  `论文中未找到足够证据回答这个问题。`

Generate a bounded Paper Map after retrieval is ready:

```bash
curl -X POST http://127.0.0.1:8000/api/papers/<paper_id>/paper-map/generate \
  -H "X-PaperPilot-Access-Token: change-me-local-beta-token"
```

Fetch a stored Paper Map:

```bash
curl http://127.0.0.1:8000/api/papers/<paper_id>/paper-map \
  -H "X-PaperPilot-Access-Token: change-me-local-beta-token"
```

Local mock embedding flow:

```bash
cp .env.example .env
# keep EMBEDDING_PROVIDER=mock for local no-key runs
# keep EMBEDDING_DIMENSION=1536 because the Stage 3A pgvector schema is locked to vector(1536)
# keep QA_PROVIDER=mock and PAPER_MAP_PROVIDER=mock in tests and offline development
```

Real provider policy:

- PaperPilot keeps `mock` as the default provider for tests and offline development.
- The canonical real provider route is DashScope/Qwen through the OpenAI-compatible SDK surface.
- `QA_PROVIDER=dashscope` uses `QA_MODEL=qwen-plus`.
- `PAPER_MAP_PROVIDER=dashscope` uses `PAPER_MAP_MODEL=qwen-plus`.
- `EMBEDDING_PROVIDER=dashscope` uses `EMBEDDING_MODEL=text-embedding-v4`.
- `EMBEDDING_DIMENSION` remains locked to `1536` to match the existing `pgvector vector(1536)` schema.
- `qwen-flash` may be used manually as a cheaper fallback, but it is not the repo default.
- Optional OpenAI compatibility may remain in the abstraction, but OpenAI is not the documented default route.
- Providers do not silently fall back to another model; if a model is unavailable or the API key is missing, the backend raises a clear configuration error.
- Live provider availability is validated by human smoke, not by offline tests.
- Existing papers that were previously embedded or mapped with `mock` should be deleted or re-generated before real DashScope smoke.
- `AI ready` by itself does not prove real model usage; verify stored provenance matches `dashscope` and the expected model ids.

Manual real DashScope smoke:

1. Copy `.env.example` to `.env`.
2. Set `DASHSCOPE_API_KEY` in `.env`.
3. Set `QA_PROVIDER=dashscope`, `PAPER_MAP_PROVIDER=dashscope`, and `EMBEDDING_PROVIDER=dashscope`.
4. Keep `QA_MODEL=qwen-plus`, `PAPER_MAP_MODEL=qwen-plus`, `EMBEDDING_MODEL=text-embedding-v4`, and `EMBEDDING_DIMENSION=1536`.
5. Run `python scripts/check_provider_config.py` and confirm the printed config matches the intended DashScope route without exposing secrets.
6. Delete any papers that were previously prepared with `mock` embeddings or `mock` Paper Maps.
7. Start backend dependencies and the API normally.
8. Run the regular upload -> parse -> embeddings -> QA -> Paper Map flow against a small paper.
9. Confirm paper embedding provenance reports `embedding_provider=dashscope` and the expected embedding model.
10. Confirm Paper Map responses report `provider=dashscope` and the expected Paper Map model.

This repo does not claim live DashScope validation is complete; the manual smoke is still required after the human configures credentials.

CORS note:

- `CORS_ALLOWED_ORIGINS` must be a JSON array because `Settings.cors_allowed_origins` is `list[str]`.
- Example: `CORS_ALLOWED_ORIGINS=["http://localhost:3000","http://127.0.0.1:3000"]`

Run lightweight parsing metrics on local sample PDFs:

```bash
mkdir -p ../eval/sample_papers
python scripts/eval_parsing.py --input-dir ../eval/sample_papers --output ../eval/results/parsing_metrics.json
```

Manual Stage 3B flow:

1. Upload a PDF.
2. Wait for `paper.status=ready`.
3. `POST /api/papers/{paper_id}/embeddings`.
4. Wait for `paper.embedding_status=ready`.
5. `POST /api/papers/{paper_id}/retrieval/search`.

Manual Stage 3C local mock QA flow:

1. Upload a PDF.
2. Wait for `paper.status=ready`.
3. Enqueue embeddings.
4. Wait for `paper.embedding_status=ready`.
5. Optionally call `POST /api/papers/{paper_id}/retrieval/search`.
6. Call `POST /api/papers/{paper_id}/qa/ask`.

Manual Stage 4A bounded Paper Map flow:

1. Upload a PDF.
2. Wait for `paper.status=ready`.
3. Enqueue embeddings.
4. Wait for `paper.embedding_status=ready` when `PAPER_MAP_RETRIEVAL_MODE` is `hybrid` or `vector`.
5. Call `POST /api/papers/{paper_id}/paper-map/generate`.
6. Call `GET /api/papers/{paper_id}/paper-map` to retrieve the stored result.

Paper Map notes:

- Paper Map uses a fixed retrieval plan over overview, problem, contributions, method, experiments, limitations, and reading-path evidence.
- Paper Map is a bounded reading-agent workflow, not a free autonomous agent.
- Paper Map default analysis text is concise Chinese and is intended to read like a Chinese reading guide.
- Evidence quotes may remain in the paper's original language.
- The default local provider is `PAPER_MAP_PROVIDER=mock`.
- `PAPER_MAP_PROVIDER=dashscope` is the canonical real route and is not exercised by offline tests.
- Stored Paper Maps include provider/model provenance and failed maps keep an internal failure reason code for smoke validation.
- Retrieval trace stays internal/secondary backend data rather than primary product content.
- Stage 4E-1 is backend-only. No frontend code is changed in this stage.
- Stage 4A does not claim real evaluation metrics.

Manual Stage 3B-Eval-lite flow:

1. Upload a PDF.
2. Wait for `paper.status=ready`.
3. Enqueue embeddings.
4. Wait for `paper.embedding_status=ready`.
5. Prepare `../eval/retrieval_questions.json`.
6. Run:

```bash
python scripts/eval_retrieval.py \
  --paper-id <paper_id> \
  --questions ../eval/retrieval_questions.json \
  --output ../eval/results/retrieval_metrics.json \
  --modes hybrid,vector,lexical \
  --top-k 5
```

Notes:

- Stage 3B-Eval-lite measures retrieval only.
- It does not measure answer quality or hallucination.
- Generated metrics depend on the provided question set.
- The current `chunk_recall_at_k` metric is question-level: it counts a hit when any returned `chunk_index` matches a labeled gold chunk for that question.
- It is not a full multi-label recall over all relevant chunks.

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
