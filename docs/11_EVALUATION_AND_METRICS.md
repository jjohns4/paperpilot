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

These metrics are intentionally limited. The goal is to track a few real signals, not build a benchmark platform.
