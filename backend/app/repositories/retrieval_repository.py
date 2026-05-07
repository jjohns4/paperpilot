"""Database retrieval helpers for vector and lexical chunk search."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.paper_chunk import PaperChunk


@dataclass(slots=True)
class RetrievalCandidate:
    """Candidate chunk returned from vector or lexical retrieval."""

    chunk_id: UUID
    paper_id: UUID
    chunk_index: int
    page_start: int
    page_end: int
    section: str | None
    text: str
    char_count: int
    vector_score: float | None = None
    lexical_score: float | None = None


class RetrievalRepository:
    """Repository for retrieval candidates over stored paper chunks."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def search_vector_candidates(
        self,
        paper_id: UUID,
        query_embedding: list[float],
        limit: int,
    ) -> list[RetrievalCandidate]:
        """Return vector-ranked chunk candidates for a paper."""

        distance = PaperChunk.embedding.cosine_distance(query_embedding)
        vector_score = (1.0 / (1.0 + distance)).label("vector_score")
        statement = (
            select(
                PaperChunk.id.label("chunk_id"),
                PaperChunk.paper_id,
                PaperChunk.chunk_index,
                PaperChunk.page_start,
                PaperChunk.page_end,
                PaperChunk.section,
                PaperChunk.text,
                PaperChunk.char_count,
                vector_score,
            )
            .where(
                PaperChunk.paper_id == paper_id,
                PaperChunk.embedding.is_not(None),
            )
            .order_by(distance.asc(), PaperChunk.chunk_index.asc())
            .limit(limit)
        )

        rows = self.session.execute(statement).all()
        return [
            RetrievalCandidate(
                chunk_id=row.chunk_id,
                paper_id=row.paper_id,
                chunk_index=row.chunk_index,
                page_start=row.page_start,
                page_end=row.page_end,
                section=row.section,
                text=row.text,
                char_count=row.char_count,
                vector_score=float(row.vector_score),
            )
            for row in rows
        ]

    def search_lexical_candidates(
        self,
        paper_id: UUID,
        query: str,
        limit: int,
    ) -> list[RetrievalCandidate]:
        """Return lexical candidates using PostgreSQL full-text search."""

        tsquery = func.plainto_tsquery("english", query)
        tsvector = func.to_tsvector("english", PaperChunk.text)
        lexical_score = func.ts_rank_cd(tsvector, tsquery).label("lexical_score")
        statement = (
            select(
                PaperChunk.id.label("chunk_id"),
                PaperChunk.paper_id,
                PaperChunk.chunk_index,
                PaperChunk.page_start,
                PaperChunk.page_end,
                PaperChunk.section,
                PaperChunk.text,
                PaperChunk.char_count,
                lexical_score,
            )
            .where(
                PaperChunk.paper_id == paper_id,
                tsvector.op("@@")(tsquery),
            )
            .order_by(lexical_score.desc(), PaperChunk.chunk_index.asc())
            .limit(limit)
        )

        rows = self.session.execute(statement).all()
        return [
            RetrievalCandidate(
                chunk_id=row.chunk_id,
                paper_id=row.paper_id,
                chunk_index=row.chunk_index,
                page_start=row.page_start,
                page_end=row.page_end,
                section=row.section,
                text=row.text,
                char_count=row.char_count,
                lexical_score=float(row.lexical_score),
            )
            for row in rows
        ]
