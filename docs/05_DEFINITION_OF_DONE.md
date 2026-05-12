# Definition of Done

## Purpose

This document defines what complete means for the current PaperPilot beta.

The project is not done when a smoke test passes.

The project is done when a real user can complete the paper reading workflow from the web UI.

## Current Complete Loop

The current beta is done only when a user can:

1. Open the web app.
2. Upload a PDF paper.
3. See parsing status.
4. Enter a paper reading workspace.
5. View the paper in the workspace.
6. Prepare AI search.
7. Generate a paper map.
8. Ask paper-specific questions.
9. Receive answers with citations.
10. Keep per-paper question history.
11. Inspect source evidence.
12. Delete papers from the library.
13. Deploy the product with Docker Compose.

Planned later extensions:

14. Save notes.
15. Export Markdown.
16. Expand into bounded agent workflows.

## Current System Requirements

The system must include:

1. Frontend UI.
2. Backend API.
3. PostgreSQL 16 database.
4. pgvector retrieval.
5. Redis + RQ background jobs.
6. PDF parsing through PyMuPDF.
7. Page-aware chunking.
8. Section-aware metadata when possible.
9. Embedding generation.
10. Grounded answer generation.
11. Citation metadata.
12. QA history persistence.
13. Source inspection.
14. LLM provider abstraction.
15. Embedding provider abstraction.
16. Mock provider for tests.
17. Basic error handling.
18. README.
19. Architecture docs.
20. Environment docs.
21. Docker Compose deployment path.
22. Smoke test checklist.
23. No committed secrets.

## Resume-Ready Bar

The project is resume-ready only when it can be explained as:

A deployable full-stack Chinese paper reading workspace with PDF parsing, RAG retrieval, citation-grounded answering, paper map generation, question-history persistence, source inspection, model abstraction, background processing, database persistence, and Docker Compose deployment.

## Not Done If

The project is not done if:

1. It only works as a local script.
2. It is only a chat box.
3. It has no paper map.
4. It has no citations.
5. It has no persistent question history.
6. It has no source inspection.
7. It has no database.
8. It has no background job path.
9. It has no provider abstraction.
10. It has no deployable Docker Compose path.
11. It cannot be used from a browser.
12. The README cannot explain how to run it.
13. The architecture cannot be defended in an interview.

## Smoke Test Rule

Smoke tests are necessary but not sufficient.

A smoke test proves that one path runs.

It does not prove that PaperPilot is complete.
