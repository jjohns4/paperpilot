# Complete Beta Bar

## Purpose

This document prevents PaperPilot from becoming too small.

PaperPilot must not be over-scoped, but it also must not be reduced to a toy MVP, smoke demo, or generic ChatPDF clone.

## Core Principle

Do not make PaperPilot big.

Do not make PaperPilot small.

Make one complete, coherent, deployable product.

## What Complete Beta Means

Complete Beta means the product is complete enough to:

1. Be deployed.
2. Be used from a browser.
3. Be shown to real users.
4. Be recorded in a demo video.
5. Be written on a resume.
6. Be defended in interviews.
7. Demonstrate full-stack AI application engineering.

## Smoke Test Is Not the Product

Smoke tests are only verification tools.

A feature is not complete just because a smoke check passes.

For example:

- A health endpoint is not a backend product.
- A chat box is not a reading workspace.
- A chunk search function is not a RAG product.
- A mock answer is not grounded QA.
- A local-only script is not a deployable product.

## Minimum Complete Product Loop

The product is too small unless a user can complete this entire loop:

1. Open the web app.
2. Upload a PDF paper.
3. Wait for parsing.
4. Enter a reading workspace.
5. See a paper map.
6. Ask a question.
7. Receive an answer with citations.
8. Save a note.
9. Export Markdown.

If any of these are missing, Complete Beta is not done.

## Required User-Facing Modules

Complete Beta must include:

1. Landing or home page.
2. Upload flow.
3. Paper list or library.
4. Paper reading workspace.
5. PDF viewer area.
6. Paper Map tab.
7. Ask tab.
8. Read tab.
9. Notes tab.
10. Markdown export action.
11. Visible loading states.
12. Visible error states.

## Required Backend Capabilities

Complete Beta must include:

1. Upload API.
2. Paper status API.
3. Paper metadata persistence.
4. PDF text extraction.
5. Page-aware chunking.
6. Embedding generation.
7. Vector retrieval.
8. Grounded QA.
9. Citation metadata.
10. Note persistence.
11. Markdown export.
12. Provider abstraction.
13. Mock provider for tests.
14. Background job handling through Redis + RQ.

## Required RAG Capabilities

Complete Beta must include:

1. Page-aware chunks.
2. Section-aware metadata when possible.
3. PostgreSQL full-text search.
4. pgvector semantic search.
5. Simple score fusion.
6. Evidence pack construction.
7. Citation-required answer schema.
8. Unsupported-answer fallback.
9. Retrieval debug visibility for development.

## Required Agent Capabilities

Complete Beta must include a controlled PaperReadingAgent that can conceptually:

1. Search paper chunks.
2. Read chunks.
3. Read page text.
4. Read section text.
5. Read paper map.
6. Save notes when user asks.
7. List notes.
8. Export notes.

The agent must be bounded and evidence-first.

## Too-Small Warning Signs

The project is too small if:

1. It is only a PDF upload plus chat box.
2. It has no paper map.
3. It has no persistent notes.
4. It has no Markdown export.
5. It has no citations.
6. It has no database.
7. It has no background processing.
8. It cannot be deployed with Docker Compose.
9. It only works on the developer's machine.
10. It cannot be explained beyond "I called an LLM API."

## Too-Big Warning Signs

The project is too big if it adds:

1. Multi-paper literature review.
2. Paper recommendation.
3. Zotero integration.
4. Browser extension.
5. OCR.
6. Figure QA.
7. Code reproduction.
8. Complex multi-agent system.
9. Enterprise permissions.
10. Payment system.
11. Cloud-native multi-service deployment.
12. Custom model training.

## Final Rule

Complete Beta is done only when the product is useful as a paper reading tool, not merely functional as a technical demo.
