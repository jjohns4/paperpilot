# Definition of Done

## Purpose

This document defines what complete means for PaperPilot Complete Beta.

## Complete Beta Is Done When

A user can:

1. Open the web app.
2. Upload a PDF paper.
3. See parsing status.
4. Enter a paper reading workspace.
5. View the paper or a PDF viewing area.
6. See a generated paper map.
7. Ask paper-specific questions.
8. Receive answers with citations.
9. Save useful answers or notes.
10. Export Markdown.

The system has:

1. Backend API.
2. Frontend UI.
3. PDF parsing.
4. Chunking with page metadata.
5. Embedding and retrieval.
6. Grounded answer generation.
7. Note persistence.
8. Export path.
9. Provider abstraction.
10. Mock provider for tests.
11. Basic error handling.
12. README.
13. Architecture docs.
14. Environment documentation.
15. Smoke test checklist.
16. No committed secrets.

## Resume-Ready Bar

The project is resume-ready only when it can be explained as:

A deployable full-stack AI reading product with PDF parsing, RAG retrieval, citation-grounded answering, controlled agent tools, notes, export, model abstraction, and basic evaluation.

## Not Done If

The project is not done if:

1. It only works as a local script.
2. It is only a chat box.
3. Answers have no citations.
4. PDF parsing is fake.
5. Notes are not persistent.
6. Export does not work.
7. The model provider is hardcoded everywhere.
8. No one else can use it from the UI.
9. The README cannot explain how to run it.
10. The architecture cannot be defended in an interview.
