# Evaluation And Metrics

PaperPilot uses a small set of real metrics that map to product quality and interview-defensible engineering work.

Current parsing-stage metrics:

- `parsing success rate`: successful PDF parses divided by attempted PDFs.
- `avg parsing time`: average parse time for successfully parsed PDFs.
- `chunk page coverage`: fraction of stored chunks whose `page_start` and `page_end` stay within the parsed page count.

Planned later-stage metrics:

- `Retrieval Recall@5`
- `citation page hit rate`
- `grounded answer rate`
- `unsupported fallback accuracy`

Stage 3B-Eval-lite:

- Retrieval eval uses human-written questions plus gold pages and optional gold chunk indices.
- Intended retrieval metrics are `gold page hit rate@K`, optional `chunk recall@K`, and `hybrid` vs `vector` / `lexical` comparison.
- Current `chunk_recall_at_k` is question-level: a labeled question counts as a hit if any returned `chunk_index` matches one of its `gold_chunk_indices`.
- It is not a full multi-label recall over every relevant chunk in the paper.
- This is not an LLM answer-accuracy evaluation.
- Real metrics must be generated from actual papers and question sets, not fabricated.

These metrics are intentionally limited. The goal is to track a few real signals, not build a benchmark platform.
