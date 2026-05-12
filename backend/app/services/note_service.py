"""Persistence service for per-paper reading notes."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.repositories.paper_note_repository import PaperNoteRepository
from app.repositories.paper_repository import PaperRepository
from app.schemas.note import NoteAppendRequest, NoteResponse, NoteUpdateRequest


class NoteServiceError(ValueError):
    """Structured service error for note operations."""

    def __init__(self, code: str, message: str, status_code: int) -> None:
        super().__init__(message)
        self.code = code
        self.status_code = status_code


class NoteService:
    """Save, load, and append persisted reading notes for one paper."""

    MAX_CONTENT_LENGTH = 200_000

    def __init__(
        self,
        session: Session,
        settings: Settings,
        *,
        paper_repository: PaperRepository | None = None,
        note_repository: PaperNoteRepository | None = None,
    ) -> None:
        self.session = session
        self.settings = settings
        self.paper_repository = paper_repository or PaperRepository(session)
        self.note_repository = note_repository or PaperNoteRepository(session)

    def _ensure_paper_exists(self, paper_id: UUID) -> None:
        if self.paper_repository.get_paper(paper_id) is None:
            raise NoteServiceError(
                "paper_not_found",
                f"Paper {paper_id} was not found.",
                404,
            )

    def get_note(self, paper_id: UUID) -> NoteResponse:
        """Return the persisted note for one paper, or an empty note if none exists."""

        self._ensure_paper_exists(paper_id)
        record = self.note_repository.get_by_paper_id(paper_id)
        if record is None:
            return NoteResponse(paper_id=paper_id, content_markdown="")
        return NoteResponse(
            paper_id=record.paper_id,
            content_markdown=record.content_markdown,
            created_at=record.created_at,
            updated_at=record.updated_at,
        )

    def save_note(self, paper_id: UUID, request: NoteUpdateRequest) -> NoteResponse:
        """Create or replace the reading note for one paper."""

        self._ensure_paper_exists(paper_id)
        record = self.note_repository.upsert(paper_id, request.content_markdown)
        return NoteResponse(
            paper_id=record.paper_id,
            content_markdown=record.content_markdown,
            created_at=record.created_at,
            updated_at=record.updated_at,
        )

    def append_note(self, paper_id: UUID, request: NoteAppendRequest) -> NoteResponse:
        """Append content to the reading note for one paper."""

        self._ensure_paper_exists(paper_id)

        existing = self.note_repository.get_by_paper_id(paper_id)
        existing_content = existing.content_markdown if existing else ""

        if request.title:
            new_block = f"## {request.title}\n\n{request.content_markdown}"
        else:
            new_block = request.content_markdown

        if existing_content:
            combined = f"{existing_content}\n\n---\n\n{new_block}"
        else:
            combined = new_block

        if len(combined) > self.MAX_CONTENT_LENGTH:
            raise NoteServiceError(
                "note_content_too_long",
                f"Note content exceeds the {self.MAX_CONTENT_LENGTH} character limit after appending.",
                400,
            )

        record = self.note_repository.upsert(paper_id, combined)
        return NoteResponse(
            paper_id=record.paper_id,
            content_markdown=record.content_markdown,
            created_at=record.created_at,
            updated_at=record.updated_at,
        )
