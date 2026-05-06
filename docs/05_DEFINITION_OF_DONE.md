# Definition of Done

## Purpose

This document defines what complete means for PaperPilot Complete Beta.

This project is not done when a smoke test passes.

This project is done when a real user can complete the paper reading workflow from the web UI.

## Complete Beta User Loop

Complete Beta is done only when a user can:

1. Open the web app.
2. Upload a PDF paper.
3. See parsing status.
4. Enter a paper reading workspace.
5. View the paper in a PDF viewer area.
6. See a generated paper map.
7. Ask paper-specific questions.
8. Receive answers with citations.
9. Save useful answers or notes.
10. Export Markdown.

## Complete Beta System Requirements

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
12. Note persistence.
13. Markdown export.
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

A deployable full-stack AI reading product with PDF parsing, RAG retrieval, citation-grounded answering, controlled agent tools, notes, export, model abstraction, background processing, database persistence, and Docker Compose deployment.

## Not Done If

The project is not done if:

1. It only works as a local script.
2. It is only a chat box.
3. It has no paper map.
4. It has no citations.
5. It has no persistent notes.
6. It has no Markdown export.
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
