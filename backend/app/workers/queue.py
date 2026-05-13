"""RQ queue helpers for PaperPilot background jobs."""

from uuid import UUID

from redis import Redis
from rq import Queue

from app.core.config import get_settings

QUEUE_NAME = "paperpilot"


def get_redis_connection() -> Redis:
    """Create a Redis connection from backend settings."""

    settings = get_settings()
    return Redis.from_url(settings.redis_url)


def get_paperpilot_queue() -> Queue:
    """Return the shared PaperPilot parsing queue."""

    return Queue(name=QUEUE_NAME, connection=get_redis_connection())


def enqueue_parse_paper(paper_id: UUID | str):
    """Enqueue a paper parsing job by paper id."""

    return get_paperpilot_queue().enqueue(
        "app.workers.parse_jobs.parse_paper_job",
        str(paper_id),
    )


def enqueue_embed_paper(paper_id: UUID | str):
    """Enqueue a paper embedding job by paper id."""

    return get_paperpilot_queue().enqueue(
        "app.workers.embedding_jobs.embed_paper_job",
        str(paper_id),
    )


def enqueue_agent_task(task_id: UUID | str):
    """Enqueue an agent task execution job by task id."""

    return get_paperpilot_queue().enqueue(
        "app.workers.agent_task_jobs.execute_agent_task_job",
        str(task_id),
    )
