"""Repository helpers for persisted Paper Maps."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.paper_map import PaperMap


class PaperMapRepository:
    """Database access for one-paper Paper Map persistence."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def get_by_paper_id(self, paper_id: UUID) -> PaperMap | None:
        """Return a stored Paper Map for one paper if present."""

        statement = select(PaperMap).where(PaperMap.paper_id == paper_id)
        return self.session.scalar(statement)

    def delete_by_paper_id(self, paper_id: UUID) -> None:
        """Stage deletion of a stored Paper Map for one paper."""

        self.session.execute(delete(PaperMap).where(PaperMap.paper_id == paper_id))

    def upsert_generated_map(
        self,
        *,
        paper_id: UUID,
        map_json: dict,
        retrieval_trace_json: list[dict],
        provider: str,
        model: str | None,
        generated_at: datetime,
    ) -> PaperMap:
        """Create or replace a successfully generated Paper Map."""

        record = self.get_by_paper_id(paper_id)
        if record is None:
            record = PaperMap(
                id=uuid4(),
                paper_id=paper_id,
                status="generated",
                map_json=map_json,
                retrieval_trace_json=retrieval_trace_json,
                provider=provider,
                model=model,
                error_message=None,
                generated_at=generated_at,
            )
        else:
            record.status = "generated"
            record.map_json = map_json
            record.retrieval_trace_json = retrieval_trace_json
            record.provider = provider
            record.model = model
            record.error_message = None
            record.generated_at = generated_at

        self.session.add(record)
        try:
            self.session.commit()
        except Exception:
            self.session.rollback()
            raise
        self.session.refresh(record)
        return record

    def upsert_failed(
        self,
        *,
        paper_id: UUID,
        map_json: dict,
        retrieval_trace_json: list[dict],
        provider: str,
        model: str | None,
        error_message: str,
        generated_at: datetime | None = None,
    ) -> PaperMap:
        """Create or replace a failed Paper Map generation record."""

        record = self.get_by_paper_id(paper_id)
        if record is None:
            record = PaperMap(
                id=uuid4(),
                paper_id=paper_id,
                status="failed",
                map_json=map_json,
                retrieval_trace_json=retrieval_trace_json,
                provider=provider,
                model=model,
                error_message=error_message,
                generated_at=generated_at,
            )
        else:
            record.status = "failed"
            record.map_json = map_json
            record.retrieval_trace_json = retrieval_trace_json
            record.provider = provider
            record.model = model
            record.error_message = error_message
            record.generated_at = generated_at

        self.session.add(record)
        try:
            self.session.commit()
        except Exception:
            self.session.rollback()
            raise
        self.session.refresh(record)
        return record
