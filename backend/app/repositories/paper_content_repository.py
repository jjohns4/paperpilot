"""Database access helpers for parsed pages and chunks."""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.paper_chunk import PaperChunk
from app.models.paper_page import PaperPage


class PaperContentRepository:
    """Repository for parsed page and chunk persistence."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def delete_existing_content(self, paper_id: UUID) -> None:
        """Remove prior parsed content before a re-parse."""

        self.session.execute(delete(PaperChunk).where(PaperChunk.paper_id == paper_id))
        self.session.execute(delete(PaperPage).where(PaperPage.paper_id == paper_id))

    def bulk_create_pages(self, pages: Sequence[PaperPage]) -> None:
        """Stage parsed pages for persistence."""

        self.session.add_all(pages)

    def bulk_create_chunks(self, chunks: Sequence[PaperChunk]) -> None:
        """Stage parsed chunks for persistence."""

        self.session.add_all(chunks)

    def list_pages_by_paper(self, paper_id: UUID) -> list[PaperPage]:
        """Return stored pages ordered by page number."""

        statement = (
            select(PaperPage)
            .where(PaperPage.paper_id == paper_id)
            .order_by(PaperPage.page_number.asc())
        )
        return list(self.session.scalars(statement))

    def list_chunks_by_paper(self, paper_id: UUID) -> list[PaperChunk]:
        """Return stored chunks ordered by chunk index."""

        statement = (
            select(PaperChunk)
            .where(PaperChunk.paper_id == paper_id)
            .order_by(PaperChunk.chunk_index.asc())
        )
        return list(self.session.scalars(statement))

    def stage_chunk_embedding_updates(self, chunks: Sequence[PaperChunk]) -> None:
        """Stage chunk embedding updates in the current transaction."""

        self.session.add_all(chunks)

    def get_chunk(self, chunk_id: UUID) -> PaperChunk | None:
        """Fetch a single chunk by id for later feature stages."""

        return self.session.get(PaperChunk, chunk_id)
