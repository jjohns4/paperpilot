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

Real OpenAI model policy:

- `EMBEDDING_PROVIDER=openai` uses `OPENAI_EMBEDDING_MODEL=text-embedding-3-small`.
- PaperPilot uses a cost-aware GPT-5.x mini-class policy for real QA and Paper Map synthesis.
- The current repo default is `gpt-5.4-mini`.
- `QA_PROVIDER=openai` uses the OpenAI Responses API with `QA_MODEL=gpt-5.4-mini`, `QA_TEMPERATURE=0.0`, and `QA_REASONING_EFFORT=low`.
- `PAPER_MAP_PROVIDER=openai` uses the OpenAI Responses API with `PAPER_MAP_MODEL=gpt-5.4-mini`, `PAPER_MAP_TEMPERATURE=0.0`, and `PAPER_MAP_REASONING_EFFORT=medium`.
- Human smoke must verify live model availability before real OpenAI runs.
- If `gpt-5.4-mini` is unavailable on the account, set `QA_MODEL` and `PAPER_MAP_MODEL` in `.env` to another available GPT-5.x mini-class model id.
- Providers do not silently fall back to `gpt-5.5`; if a model is unavailable or the API key is missing, the backend raises a clear configuration error.
- Live model availability is validated by human smoke, not by offline tests.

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
- `PAPER_MAP_PROVIDER=openai` is supported through provider abstraction but is not used in tests.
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
