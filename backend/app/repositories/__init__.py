"""Repository layer for PaperPilot backend."""

from app.repositories.paper_content_repository import PaperContentRepository
from app.repositories.paper_repository import PaperRepository

__all__ = ["PaperRepository", "PaperContentRepository"]
