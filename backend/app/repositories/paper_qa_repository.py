"""Repository helpers for persisted QA history."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.paper_qa_interaction import PaperQAInteraction


class PaperQARepository:
    """Database access for per-paper QA interaction history."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def create_interaction(
        self,
        *,
        paper_id: UUID,
        question: str,
        answer: str,
        status: str,
        error_code: str | None,
        error_message: str | None,
        citations_json: list[dict],
        evidence_json: list[dict],
    ) -> PaperQAInteraction:
        """Persist one QA interaction and return the stored record."""

        interaction = PaperQAInteraction(
            id=uuid4(),
            paper_id=paper_id,
            question=question,
            answer=answer,
            status=status,
            error_code=error_code,
            error_message=error_message,
            citations_json=citations_json,
            evidence_json=evidence_json,
        )
        self.session.add(interaction)
        try:
            self.session.commit()
        except Exception:
            self.session.rollback()
            raise
        self.session.refresh(interaction)
        return interaction

    def list_by_paper_id(self, paper_id: UUID) -> list[PaperQAInteraction]:
        """Return one paper's QA interactions in chronological order."""

        statement = (
            select(PaperQAInteraction)
            .where(PaperQAInteraction.paper_id == paper_id)
            .order_by(PaperQAInteraction.created_at.asc(), PaperQAInteraction.id.asc())
        )
        return list(self.session.scalars(statement))

    def delete_by_paper_id(self, paper_id: UUID) -> int:
        """Delete one paper's QA interactions and return the deleted row count."""

        result = self.session.execute(
            delete(PaperQAInteraction).where(PaperQAInteraction.paper_id == paper_id),
        )
        return int(result.rowcount or 0)
