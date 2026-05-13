"""Hybrid retrieval service over embedded paper chunks."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.providers.embedding_provider import (
    EmbeddingProvider,
    EmbeddingProviderConfigurationError,
    EmbeddingProviderError,
    get_embedding_provider,
)
from app.rag.paper_structure import is_low_value_evidence
from app.repositories.paper_repository import PaperRepository
from app.repositories.retrieval_repository import RetrievalCandidate, RetrievalRepository
from app.schemas.paper import RetrievalRequest, RetrievalResponse, RetrievedChunk


class RetrievalServiceError(ValueError):
    """Structured retrieval error for API mapping."""

    def __init__(self, code: str, message: str, status_code: int) -> None:
        super().__init__(message)
        self.code = code
        self.status_code = status_code


@dataclass(slots=True)
class _MergedCandidate:
    """Internal fused candidate used for hybrid ranking."""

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
    final_score: float = 0.0


class RetrievalService:
    """Service for lexical, vector, and hybrid retrieval over paper chunks."""

    _LOW_VALUE_SCORE_MULTIPLIER = 0.1

    def __init__(
        self,
        session: Session,
        settings: Settings,
        provider: EmbeddingProvider | None = None,
    ) -> None:
        self.session = session
        self.settings = settings
        self.paper_repository = PaperRepository(session)
        self.retrieval_repository = RetrievalRepository(session)
        self._provider = provider

    def _get_provider(self) -> EmbeddingProvider:
        """Lazily instantiate the configured embedding provider."""

        if self._provider is None:
            self._provider = get_embedding_provider(self.settings)
        return self._provider

    def _resolve_top_k(self, requested_top_k: int | None) -> int:
        """Resolve top-k with defaults and cap enforcement."""

        top_k = requested_top_k or self.settings.retrieval_default_top_k
        if top_k <= 0:
            raise RetrievalServiceError(
                "invalid_retrieval_top_k",
                "Retrieval top_k must be positive.",
                400,
            )
        if top_k > self.settings.retrieval_max_top_k:
            raise RetrievalServiceError(
                "invalid_retrieval_top_k",
                f"Retrieval top_k must be less than or equal to {self.settings.retrieval_max_top_k}.",
                400,
            )
        return top_k

    def _embed_query(self, query: str) -> list[float]:
        """Embed the user query for vector-based retrieval modes."""

        try:
            provider = self._get_provider()
        except EmbeddingProviderConfigurationError as exc:
            raise RetrievalServiceError(
                "embedding_provider_unavailable",
                str(exc),
                503,
            ) from exc

        try:
            vectors = provider.embed_texts([query])
        except EmbeddingProviderError as exc:
            raise RetrievalServiceError(
                "query_embedding_failed",
                str(exc),
                503,
            ) from exc

        if len(vectors) != 1:
            raise RetrievalServiceError(
                "query_embedding_failed",
                "Embedding provider returned an unexpected number of query vectors.",
                503,
            )

        vector = vectors[0]
        if len(vector) != self.settings.embedding_dimension:
            raise RetrievalServiceError(
                "query_embedding_dimension_mismatch",
                f"Query embedding dimension mismatch: expected {self.settings.embedding_dimension}, got {len(vector)}.",
                500,
            )

        return vector

    @classmethod
    def _quality_adjusted_score(
        cls,
        *,
        base_score: float,
        section: str | None,
        text: str,
    ) -> float:
        """Downweight front matter / references without fabricating new evidence."""

        if is_low_value_evidence(section, text):
            return base_score * cls._LOW_VALUE_SCORE_MULTIPLIER
        return base_score

    def _fuse_candidates(
        self,
        vector_candidates: list[RetrievalCandidate],
        lexical_candidates: list[RetrievalCandidate],
        top_k: int,
    ) -> list[RetrievedChunk]:
        """Fuse vector and lexical candidates with simple weighted normalization."""

        merged: dict[UUID, _MergedCandidate] = {}

        for candidate in vector_candidates:
            merged[candidate.chunk_id] = _MergedCandidate(
                chunk_id=candidate.chunk_id,
                paper_id=candidate.paper_id,
                chunk_index=candidate.chunk_index,
                page_start=candidate.page_start,
                page_end=candidate.page_end,
                section=candidate.section,
                text=candidate.text,
                char_count=candidate.char_count,
                vector_score=candidate.vector_score,
            )

        for candidate in lexical_candidates:
            existing = merged.get(candidate.chunk_id)
            if existing is None:
                merged[candidate.chunk_id] = _MergedCandidate(
                    chunk_id=candidate.chunk_id,
                    paper_id=candidate.paper_id,
                    chunk_index=candidate.chunk_index,
                    page_start=candidate.page_start,
                    page_end=candidate.page_end,
                    section=candidate.section,
                    text=candidate.text,
                    char_count=candidate.char_count,
                    lexical_score=candidate.lexical_score,
                )
            else:
                existing.lexical_score = candidate.lexical_score

        vector_max = max(
            (candidate.vector_score or 0.0) for candidate in vector_candidates
        ) if vector_candidates else 0.0
        lexical_max = max(
            (candidate.lexical_score or 0.0) for candidate in lexical_candidates
        ) if lexical_candidates else 0.0
        total_weight = self.settings.retrieval_vector_weight + self.settings.retrieval_lexical_weight

        for candidate in merged.values():
            vector_component = (
                (candidate.vector_score or 0.0) / vector_max if vector_max > 0 else 0.0
            )
            lexical_component = (
                (candidate.lexical_score or 0.0) / lexical_max if lexical_max > 0 else 0.0
            )
            raw_score = (
                (self.settings.retrieval_vector_weight * vector_component)
                + (self.settings.retrieval_lexical_weight * lexical_component)
            ) / total_weight
            candidate.final_score = self._quality_adjusted_score(
                base_score=raw_score,
                section=candidate.section,
                text=candidate.text,
            )

        ranked = sorted(
            merged.values(),
            key=lambda candidate: (
                -candidate.final_score,
                -(candidate.vector_score or 0.0),
                -(candidate.lexical_score or 0.0),
                candidate.chunk_index,
                str(candidate.chunk_id),
            ),
        )[:top_k]

        return [
            RetrievedChunk(
                chunk_id=candidate.chunk_id,
                paper_id=candidate.paper_id,
                chunk_index=candidate.chunk_index,
                page_start=candidate.page_start,
                page_end=candidate.page_end,
                section=candidate.section,
                text=candidate.text,
                char_count=candidate.char_count,
                vector_score=candidate.vector_score,
                lexical_score=candidate.lexical_score,
                final_score=candidate.final_score,
                rank=index,
            )
            for index, candidate in enumerate(ranked, start=1)
        ]

    def _build_single_mode_results(
        self,
        candidates: list[RetrievalCandidate],
        top_k: int,
        *,
        score_field: str,
    ) -> list[RetrievedChunk]:
        """Build deterministic results for lexical-only or vector-only modes."""

        ranked = sorted(
            candidates,
            key=lambda candidate: (
                -self._quality_adjusted_score(
                    base_score=(getattr(candidate, score_field) or 0.0),
                    section=candidate.section,
                    text=candidate.text,
                ),
                candidate.chunk_index,
                str(candidate.chunk_id),
            ),
        )[:top_k]

        return [
            RetrievedChunk(
                chunk_id=candidate.chunk_id,
                paper_id=candidate.paper_id,
                chunk_index=candidate.chunk_index,
                page_start=candidate.page_start,
                page_end=candidate.page_end,
                section=candidate.section,
                text=candidate.text,
                char_count=candidate.char_count,
                vector_score=candidate.vector_score,
                lexical_score=candidate.lexical_score,
                final_score=self._quality_adjusted_score(
                    base_score=(getattr(candidate, score_field) or 0.0),
                    section=candidate.section,
                    text=candidate.text,
                ),
                rank=index,
            )
            for index, candidate in enumerate(ranked, start=1)
        ]

    def search(self, paper_id: UUID, request: RetrievalRequest) -> RetrievalResponse:
        """Return ranked retrieval evidence chunks for a paper query."""

        query = request.query.strip()
        if not query:
            raise RetrievalServiceError(
                "empty_retrieval_query",
                "Query must not be empty.",
                400,
            )

        paper = self.paper_repository.get_paper(paper_id)
        if paper is None:
            raise RetrievalServiceError(
                "paper_not_found",
                f"Paper {paper_id} was not found.",
                404,
            )

        if paper.status != "ready":
            raise RetrievalServiceError(
                "paper_not_ready_for_retrieval",
                "Paper parsing must be ready before retrieval can run.",
                409,
            )

        top_k = self._resolve_top_k(request.top_k)
        candidate_limit = max(top_k, top_k * self.settings.retrieval_candidate_multiplier)

        vector_candidates: list[RetrievalCandidate] = []
        lexical_candidates: list[RetrievalCandidate] = []

        if request.mode in {"vector", "hybrid"}:
            if paper.embedding_status != "ready":
                raise RetrievalServiceError(
                    "paper_embeddings_not_ready",
                    "Paper embeddings must be ready before vector or hybrid retrieval can run.",
                    409,
                )
            query_embedding = self._embed_query(query)
            vector_candidates = self.retrieval_repository.search_vector_candidates(
                paper_id,
                query_embedding,
                candidate_limit,
            )

        if request.mode in {"lexical", "hybrid"}:
            lexical_candidates = self.retrieval_repository.search_lexical_candidates(
                paper_id,
                query,
                candidate_limit,
            )

        if request.mode == "vector":
            chunks = self._build_single_mode_results(
                vector_candidates,
                top_k,
                score_field="vector_score",
            )
        elif request.mode == "lexical":
            chunks = self._build_single_mode_results(
                lexical_candidates,
                top_k,
                score_field="lexical_score",
            )
        else:
            chunks = self._fuse_candidates(vector_candidates, lexical_candidates, top_k)

        return RetrievalResponse(
            paper_id=paper.id,
            query=query,
            mode=request.mode,
            top_k=top_k,
            chunks=chunks,
        )
