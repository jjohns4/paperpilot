# PaperPilot Project Constitution

## Purpose

This document is the highest-level rulebook for PaperPilot.

All product decisions, architecture decisions, Codex tasks, implementation plans, and skills must follow it.

If another document conflicts with this one, this document wins unless the human explicitly changes it.

## Project Identity

Project name: PaperPilot

Active target: PaperPilot Complete Beta

PaperPilot is a web-based Chinese paper reading workspace for academic PDF papers.

It helps users transform a PDF paper into a structured, searchable, evidence-grounded reading workflow.

Current working flow:

Upload PDF → parse paper → prepare AI search → generate paper map → ask grounded questions → inspect sources and QA history

Planned later extensions:

- save notes
- export Markdown
- bounded reading agent tasks
- evaluation report generation

## Why This Exists

Paper reading is hard because:

1. Papers are long.
2. Important information is scattered.
3. Generic PDF chatbots often answer without evidence.
4. Users need reusable notes, not temporary chat.
5. Students and engineers need paper understanding for research, projects, interviews, and technical learning.

PaperPilot exists to solve these problems through a focused reading workspace.

## What PaperPilot Is

PaperPilot is:

1. A PDF paper reading workspace.
2. A structured paper understanding tool.
3. A grounded RAG application.
4. A deployable full-stack AI product.
5. A project for demonstrating AI system, backend, frontend, and product engineering ability.

## What PaperPilot Is Not

PaperPilot is not:

1. A generic PDF chatbot.
2. A general office document assistant.
3. A citation manager.
4. A Zotero or EndNote replacement.
5. A paper recommendation system.
6. A literature review automation platform.
7. A code reproduction agent.
8. A browser extension.
9. A team collaboration SaaS.
10. A full OCR product.
11. A formula derivation engine.
12. A figure or chart visual QA system.
13. An enterprise knowledge base platform.
14. A mock demo with no persistent product state.

## One-Version Rule

The current development cycle has only one target:

PaperPilot Complete Beta.

Do not create v1/v2/v3 plans during implementation.

Complete Beta must be deployable, demonstrable, resume-ready, and interview-defensible.

Future improvements are allowed only after Complete Beta is complete.

## Product Priorities

1. Real usability over technical showmanship.
2. Reading workflow over generic chat.
3. Evidence-grounded answers over fluent unsupported answers.
4. Clear engineering boundaries over fast hacks.
5. Deployable product over local demo.
6. Small complete slices over large unfinished systems.
7. User-facing clarity over hidden backend complexity.
8. Interview defensibility over buzzword stuffing.

## Required Complete Beta Capabilities

Current Complete Beta work must support:

1. Web frontend.
2. PDF upload.
3. Paper list or library.
4. Reading workspace.
5. PDF viewer or equivalent reading area.
6. Backend API.
7. PDF text extraction.
8. Paper parsing status.
9. Page-aware chunks.
10. Section-aware metadata when possible.
11. AI search preparation via embeddings.
12. Vector retrieval.
13. Grounded question answering.
14. Citations linked to source page and chunk.
15. Paper map generation.
16. Question history persistence.
17. Citation and source inspection.
18. LLM provider abstraction.
19. Mock provider for tests.
20. Basic error handling.
21. README.
22. Architecture documentation.
23. Deployment documentation.
24. Smoke test checklist.

Planned later extensions:

- persistent notes
- Markdown export
- bounded reading-agent tools
- formal evaluation report

## Hard Stop Conditions

Stop and ask for review if a task requires:

1. Expanding beyond the fixed scope.
2. Installing dependencies.
3. Changing Python or Node versions.
4. Using Docker Compose before it is available.
5. Cloud accounts or credentials.
6. A new database or vector database.
7. A new framework.
8. Changing LLM provider strategy away from the locked route.
9. Weakening citation requirements.
10. Turning the product into a generic chatbot.
11. Ambiguous product behavior.

## Final Principle

Build one coherent, deployable, user-facing AI reading product.

Do not build many half-finished features.
