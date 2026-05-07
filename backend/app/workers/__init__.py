"""Background worker modules for PaperPilot backend."""

from app.workers.embedding_jobs import embed_paper_job
from app.workers.parse_jobs import parse_paper_job
from app.workers.queue import (
    enqueue_embed_paper,
    enqueue_parse_paper,
    get_paperpilot_queue,
    get_redis_connection,
)

__all__ = [
    "embed_paper_job",
    "enqueue_embed_paper",
    "enqueue_parse_paper",
    "get_paperpilot_queue",
    "get_redis_connection",
    "parse_paper_job",
]
