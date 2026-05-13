# Real Evaluation

This directory holds the real evaluation inputs and outputs for PaperPilot.

Use real papers only. The example file is a template, not a benchmark result.

## Input format

Copy `real_questions.example.json` to `real_questions.json` and replace the placeholder paper references with real paper IDs or aliases.

Each question supports:

- `paper_id` or `paper_alias`
- `question`
- `question_type`
- `gold_pages`
- `gold_answer_points`
- optional `notes`

Supported `question_type` values:

- `method`
- `contribution`
- `experiment`
- `limitation`
- `dataset`
- `metric`
- `background`
- `cross_section`

`gold_pages` must contain at least one positive page number. `gold_answer_points` is a human-authored checklist for manual review.

## Output files

Generated reports should be written to `eval/results/`:

- `real_retrieval_report.json`
- `real_qa_report.json`
- `real_eval_report.md`

## Running the first real eval

1. Prepare at least 3 real papers with parsed text and embeddings ready.
2. Curate a question set with real paper IDs or aliases.
3. Run retrieval eval.
4. Run QA eval.
5. Generate the combined markdown report.

Do not use synthetic smoke numbers as product truth or resume-grade evidence.
