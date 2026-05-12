# Scope Boundary

## Purpose

This document prevents scope creep.

PaperPilot Complete Beta must stay focused enough to finish, deploy, demo, and defend in interviews.

## In Scope

The following are in scope for the current product baseline:

1. Single-paper PDF upload.
2. PDF text extraction.
3. Paper parsing status.
4. Page-aware chunking.
5. Section-aware metadata when possible.
6. Embedding and vector retrieval.
7. Evidence-first grounded QA.
8. Citation display.
9. Paper map generation.
10. QA history persistence.
11. Source inspection.
12. Reading workspace layout.
13. Private beta token gate.
14. Basic deployment path.
15. Basic smoke test checklist.

Planned later:

16. Notes.
17. Markdown export.
18. Bounded agent tools.

## Out of Scope

The following are out of scope:

1. Multi-paper comparison.
2. Literature review across many papers.
3. Paper recommendation.
4. Web search over arXiv, Semantic Scholar, Google Scholar, or the internet.
5. Zotero integration.
6. Browser extension.
7. Complex OCR.
8. Handwritten PDFs.
9. Formula-level symbolic reasoning.
10. Figure or chart visual QA.
11. Code reproduction.
12. Automatic experiment reproduction.
13. Team collaboration.
14. Enterprise permissions.
15. Payment and billing.
16. Fine-tuning.
17. Training custom LLMs.
18. Complex multi-agent frameworks.
19. Unbounded autonomous agents.
20. Trend-driven framework rewrites.

## Defer Rule

If a feature is useful but not required for the current fixed flow, defer it.

Current fixed flow:

Upload PDF → parse paper → prepare AI search → generate paper map → ask grounded questions → inspect sources / QA history

## Cut Rule

Cut a feature if it:

1. Makes PaperPilot more generic.
2. Weakens the paper reading identity.
3. Delays the complete beta.
4. Requires major new infrastructure.
5. Makes the product harder to explain in interviews.
6. Does not improve the user reading workflow.
