"""Persistence service for per-paper QA history."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.paper_qa_interaction import PaperQAInteraction
from app.repositories.paper_qa_repository import PaperQARepository
from app.repositories.paper_repository import PaperRepository
from app.schemas.paper import (
    QAAnswer,
    QACitationPreview,
    QAEvidencePreview,
    QAHistoryInteraction,
)


class QAHistoryServiceError(ValueError):
    """Structured service error for QA history operations."""

    def __init__(self, code: str, message: str, status_code: int) -> None:
        super().__init__(message)
        self.code = code
        self.status_code = status_code


class QAHistoryService:
    """Save, load, and clear persisted QA interactions for one paper."""

    def __init__(
        self,
        session: Session,
        settings: Settings,
        *,
        paper_repository: PaperRepository | None = None,
        repository: PaperQARepository | None = None,
    ) -> None:
        self.session = session
        self.settings = settings
        self.paper_repository = paper_repository or PaperRepository(session)
        self.repository = repository or PaperQARepository(session)

    def ensure_paper_exists(self, paper_id: UUID) -> None:
        """Fail with a structured error when the paper does not exist."""

        if self.paper_repository.get_paper(paper_id) is None:
            raise QAHistoryServiceError(
                "paper_not_found",
                f"Paper {paper_id} was not found.",
                404,
            )

    @staticmethod
    def _load_citations(value: object) -> list[QACitationPreview]:
        if not isinstance(value, list):
            raise QAHistoryServiceError(
                "qa_history_persistence_invalid",
                "Stored QA citation history is invalid.",
                500,
            )

        try:
            return [QACitationPreview.model_validate(item) for item in value]
        except ValidationError as exc:
            raise QAHistoryServiceError(
                "qa_history_persistence_invalid",
                "Stored QA citation history is invalid.",
                500,
            ) from exc

    @staticmethod
    def _load_evidence(value: object) -> list[QAEvidencePreview]:
        if not isinstance(value, list):
            raise QAHistoryServiceError(
                "qa_history_persistence_invalid",
                "Stored QA evidence history is invalid.",
                500,
            )

        try:
            return [QAEvidencePreview.model_validate(item) for item in value]
        except ValidationError as exc:
            raise QAHistoryServiceError(
                "qa_history_persistence_invalid",
                "Stored QA evidence history is invalid.",
                500,
            ) from exc

    @staticmethod
    def _serialize_items(items: list[Any]) -> list[dict[str, Any]]:
        return [item.model_dump(mode="json") for item in items]

    def _build_history_interaction(
        self,
        interaction: PaperQAInteraction,
    ) -> QAHistoryInteraction:
        """Build a response-safe QA history item from one stored record."""

        return QAHistoryInteraction(
            id=interaction.id,
            paper_id=interaction.paper_id,
            question=interaction.question,
            answer=interaction.answer,
            status=interaction.status,
            error_code=interaction.error_code,
            error_message=interaction.error_message,
            citations=self._load_citations(interaction.citations_json),
            evidence=self._load_evidence(interaction.evidence_json),
            created_at=interaction.created_at,
        )

    def save_answer(self, paper_id: UUID, answer: QAAnswer) -> QAHistoryInteraction:
        """Persist one answered or unsupported QA result."""

        status = "unsupported" if answer.unsupported else "answered"
        interaction = self.repository.create_interaction(
            paper_id=paper_id,
            question=answer.query,
            answer=answer.answer,
            status=status,
            error_code=answer.reason_code,
            error_message=None,
            citations_json=self._serialize_items(answer.citations),
            evidence_json=self._serialize_items(answer.evidence_chunks),
        )
        return self._build_history_interaction(interaction)

    def save_failed(
        self,
        *,
        paper_id: UUID,
        question: str,
        error_code: str,
        error_message: str,
    ) -> QAHistoryInteraction:
        """Persist one failed QA attempt with product-safe error details."""

        interaction = self.repository.create_interaction(
            paper_id=paper_id,
            question=question,
            answer="",
            status="failed",
            error_code=error_code,
            error_message=error_message,
            citations_json=[],
            evidence_json=[],
        )
        return self._build_history_interaction(interaction)

    def list_history(self, paper_id: UUID) -> list[QAHistoryInteraction]:
        """Return one paper's persisted QA history."""

        self.ensure_paper_exists(paper_id)
        return [
            self._build_history_interaction(interaction)
            for interaction in self.repository.list_by_paper_id(paper_id)
        ]

    def clear_history(self, paper_id: UUID) -> dict[str, Any]:
        """Delete one paper's persisted QA history."""

        self.ensure_paper_exists(paper_id)
        deleted_count = self.repository.delete_by_paper_id(paper_id)
        try:
            self.session.commit()
        except Exception:
            self.session.rollback()
            raise
        return {
            "deleted": True,
            "paper_id": paper_id,
            "deleted_count": deleted_count,
            "message": "当前论文的问答记录已清空。",
        }
