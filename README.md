# PaperPilot

PaperPilot is a web-based AI reading workspace for academic PDF papers.

Core flow:

Upload PDF → parse paper → generate paper map → ask grounded questions → save notes → export Markdown.

This repository is being built as one complete productizable beta, not as a toy ChatPDF demo.

## Current Status

Stage -1 / Stage 0 planning and repository foundation.

For the current audited repository state, remaining Complete Beta gaps, and fixed next-stage order, see `docs/12_STAGE_GATE_REVIEW.md`.

For the frontend workspace hierarchy and product-facing UI plan, see `docs/13_UI_WORKSPACE_BLUEPRINT.md`.

No business code should be implemented before the project constitution, scope boundary, workflow rules, and Codex skills are in place.

## Product Boundary

PaperPilot is:

- a PDF paper reading workspace
- a structured paper understanding tool
- a grounded RAG application
- a controlled reading agent
- a note-taking and Markdown export tool
- a deployable full-stack AI product

PaperPilot is not:

- a generic PDF chatbot
- a citation manager
- a paper recommender
- a code reproduction agent
- a multi-paper research agent
- an enterprise knowledge base platform

## Planned Tech Direction

Frontend: Next.js + TypeScript + Tailwind CSS  
Backend: FastAPI + Python  
Database: PostgreSQL + pgvector  
Worker: Redis + Celery/RQ  
PDF parsing: PyMuPDF first  
LLM: provider abstraction with OpenAI first  
Agent: bounded PaperReadingAgent  
RAG: citation-required evidence-first retrieval
