"""RQ jobs for background paper embedding."""

from uuid import UUID

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.services.embedding_service import EmbeddingService


def embed_paper_job(paper_id: str) -> None:
    """Generate and persist embeddings for one parsed paper."""

    settings = get_settings()
    with SessionLocal() as session:
        service = EmbeddingService(session, settings)
        service.embed_paper(UUID(str(paper_id)))
