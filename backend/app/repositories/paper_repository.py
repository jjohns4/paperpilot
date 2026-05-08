"""Repository functions for paper persistence."""

from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.paper import Paper


class PaperRepository:
    """Database access for paper metadata."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def create_paper(
        self,
        *,
        paper_id: UUID,
        original_filename: str,
        stored_filename: str,
        storage_path: str,
        content_type: str,
        file_size_bytes: int,
        status: str = "uploaded",
        title: str | None = None,
        error_message: str | None = None,
    ) -> Paper:
        paper = Paper(
            id=paper_id,
            title=title,
            original_filename=original_filename,
            stored_filename=stored_filename,
            storage_path=storage_path,
            content_type=content_type,
            file_size_bytes=file_size_bytes,
            status=status,
            error_message=error_message,
        )
        self.session.add(paper)
        try:
            self.session.commit()
        except Exception:
            self.session.rollback()
            raise
        self.session.refresh(paper)
        return paper

    def save(self, paper: Paper) -> Paper:
        """Persist updates to an existing paper record."""

        self.session.add(paper)
        try:
            self.session.commit()
        except Exception:
            self.session.rollback()
            raise
        self.session.refresh(paper)
        return paper

    def save_embedding_state(self, paper: Paper) -> Paper:
        """Persist embedding-related updates to a paper record."""

        return self.save(paper)

    def get_paper(self, paper_id: UUID) -> Paper | None:
        return self.session.get(Paper, paper_id)

    def delete_paper(self, paper_id: UUID) -> bool:
        """Stage deletion of a paper row in the current transaction."""

        result = self.session.execute(delete(Paper).where(Paper.id == paper_id))
        return bool(result.rowcount)

    def list_papers(self) -> list[Paper]:
        statement = select(Paper).order_by(Paper.created_at.desc())
        return list(self.session.scalars(statement))
