"""RQ jobs for background paper parsing."""

from uuid import UUID

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.services.parsing_service import ParsingService


def parse_paper_job(paper_id: str) -> None:
    """Parse a single uploaded paper into pages and chunks."""

    settings = get_settings()
    with SessionLocal() as session:
        service = ParsingService(session, settings)
        service.parse_paper(UUID(str(paper_id)))
