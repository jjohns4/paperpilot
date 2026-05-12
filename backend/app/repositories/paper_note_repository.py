"""Repository helpers for persisted per-paper reading notes."""

from __future__ import annotations

from uuid import UUID, uuid4

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.paper_note import PaperNote


class PaperNoteRepository:
    """Database access for one-paper note persistence."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def get_by_paper_id(self, paper_id: UUID) -> PaperNote | None:
        """Return the stored note for one paper if present."""

        statement = select(PaperNote).where(PaperNote.paper_id == paper_id)
        return self.session.scalar(statement)

    def upsert(self, paper_id: UUID, content_markdown: str) -> PaperNote:
        """Create or replace the note for one paper."""

        record = self.get_by_paper_id(paper_id)
        if record is None:
            record = PaperNote(
                id=uuid4(),
                paper_id=paper_id,
                content_markdown=content_markdown,
            )
        else:
            record.content_markdown = content_markdown

        self.session.add(record)
        try:
            self.session.commit()
        except Exception:
            self.session.rollback()
            raise
        self.session.refresh(record)
        return record

    def delete_by_paper_id(self, paper_id: UUID) -> None:
        """Stage deletion of a stored note for one paper."""

        self.session.execute(delete(PaperNote).where(PaperNote.paper_id == paper_id))
