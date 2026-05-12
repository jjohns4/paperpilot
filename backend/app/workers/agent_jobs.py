"""RQ jobs for background agent task execution."""

from uuid import UUID

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.services.reading_agent_service import ReadingAgentService


def execute_agent_task_job(task_id: str) -> None:
    """Execute one bounded reading agent task in the background."""

    settings = get_settings()
    with SessionLocal() as session:
        service = ReadingAgentService(session, settings)
        service.execute(UUID(str(task_id)))
