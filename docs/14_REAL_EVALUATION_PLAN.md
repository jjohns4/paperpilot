# Real Evaluation Plan

PaperPilot is now a paper reading workspace, not a synthetic benchmark demo.

This stage establishes the first real evaluation workflow based on human-authored questions and real paper outputs.

## What counts as real evaluation

- Real papers already parsed and embedded in the local database.
- Human-authored questions with explicit gold pages.
- Human-authored gold answer points for manual review.
- Real retrieval and QA outputs produced by the current backend.

## What does not count

- Synthetic smoke questions.
- Placeholder examples from `eval/real_questions.example.json`.
- Fabricated accuracy numbers.
- Any metric that mixes mock results with real paper outputs.

## Eval inputs

See `eval/README.md` and `eval/real_questions.example.json`.

## First-stage outputs

- Retrieval: `recall_at_3`, `recall_at_5`, `gold_page_hit_at_3`, `gold_page_hit_at_5`.
- QA: `has_citation`, `citation_page_hit`, `unsupported_answer_detected`, `manual_review_required`, and failed counts.
- Markdown: a combined report at `eval/results/real_eval_report.md`.

## Resume-safe claim

The resume-safe metrics must come from the real question set and real model outputs. Synthetic smoke metrics are useful for developer confidence, but they are not product proof.
