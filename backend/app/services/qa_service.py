"""Grounded QA service over retrieved paper evidence."""

from __future__ import annotations

from dataclasses import dataclass
import re
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.providers.qa_provider import (
    QAEvidenceBlock,
    QAProvider,
    QAProviderConfigurationError,
    QAProviderError,
    get_qa_provider,
)
from app.rag.qa_prompting import UNSUPPORTED_ANSWER_TEXT
from app.schemas.paper import Citation, QAAnswer, QARequest, RetrievedChunk, RetrievalRequest
from app.services.retrieval_service import RetrievalService, RetrievalServiceError


class QAServiceError(ValueError):
    """Structured QA error for API mapping."""

    def __init__(self, code: str, message: str, status_code: int) -> None:
        super().__init__(message)
        self.code = code
        self.status_code = status_code


@dataclass(frozen=True, slots=True)
class _PreparedEvidence:
    """Prepared evidence chunk paired with its citation block."""

    chunk: RetrievedChunk
    block: QAEvidenceBlock


class QAService:
    """Service for grounded question answering over one paper."""

    _INLINE_CITATION_PATTERN = re.compile(r"\[\d+\]")

    def __init__(
        self,
        session: Session,
        settings: Settings,
        *,
        retrieval_service: RetrievalService | None = None,
        provider: QAProvider | None = None,
    ) -> None:
        self.session = session
        self.settings = settings
        self.retrieval_service = retrieval_service or RetrievalService(session, settings)
        self._provider = provider

    def _get_provider(self) -> QAProvider:
        """Lazily instantiate the configured QA provider."""

        if self._provider is None:
            self._provider = get_qa_provider(self.settings)
        return self._provider

    def _limit_evidence(self, chunks: list[RetrievedChunk]) -> list[_PreparedEvidence]:
        """Limit evidence by chunk count and total characters while preserving rank."""

        prepared: list[_PreparedEvidence] = []
        total_chars = 0
        for index, chunk in enumerate(chunks[: self.settings.qa_max_context_chunks], start=1):
            remaining_chars = self.settings.qa_max_context_chars - total_chars
            if remaining_chars <= 0:
                break

            block_text = chunk.text[:remaining_chars]
            if not block_text:
                break

            citation_id = f"[{index}]"
            prepared.append(
                _PreparedEvidence(
                    chunk=chunk,
                    block=QAEvidenceBlock(
                        citation_id=citation_id,
                        chunk_id=str(chunk.chunk_id),
                        chunk_index=chunk.chunk_index,
                        page_start=chunk.page_start,
                        page_end=chunk.page_end,
                        section=chunk.section,
                        text=block_text,
                    ),
                )
            )
            total_chars += len(block_text)

            if total_chars >= self.settings.qa_max_context_chars:
                break

        return prepared

    @classmethod
    def _answer_contains_invalid_inline_citations(
        cls,
        answer: str,
        valid_citation_ids: set[str],
    ) -> bool:
        """Return whether the answer text contains unsupported inline citation markers."""

        inline_citations = set(cls._INLINE_CITATION_PATTERN.findall(answer))
        return any(citation_id not in valid_citation_ids for citation_id in inline_citations)

    @staticmethod
    def _fallback_answer(
        paper_id: UUID,
        query: str,
        retrieval_mode: str,
        top_k: int,
        evidence_chunks: list[RetrievedChunk],
    ) -> QAAnswer:
        """Build a consistent unsupported QA response."""

        return QAAnswer(
            paper_id=paper_id,
            query=query,
            answer=UNSUPPORTED_ANSWER_TEXT,
            unsupported=True,
            citations=[],
            evidence_chunks=evidence_chunks,
            retrieval_mode=retrieval_mode,
            top_k=top_k,
        )

    def ask_question(self, paper_id: UUID, request: QARequest) -> QAAnswer:
        """Answer a paper question using retrieved evidence only."""

        query = request.query.strip()
        if not query:
            raise QAServiceError("empty_qa_query", "Query must not be empty.", 400)

        try:
            retrieval_response = self.retrieval_service.search(
                paper_id,
                RetrievalRequest(
                    query=query,
                    top_k=request.top_k,
                    mode=request.retrieval_mode,
                ),
            )
        except RetrievalServiceError as exc:
            raise QAServiceError(exc.code, str(exc), exc.status_code) from exc

        if not retrieval_response.chunks:
            return self._fallback_answer(
                paper_id=retrieval_response.paper_id,
                query=query,
                retrieval_mode=request.retrieval_mode,
                top_k=retrieval_response.top_k,
                evidence_chunks=[],
            )

        prepared_evidence = self._limit_evidence(retrieval_response.chunks)
        evidence_chunks = [item.chunk for item in prepared_evidence]
        evidence_blocks = [item.block for item in prepared_evidence]

        if not evidence_blocks:
            return self._fallback_answer(
                paper_id=retrieval_response.paper_id,
                query=query,
                retrieval_mode=request.retrieval_mode,
                top_k=retrieval_response.top_k,
                evidence_chunks=[],
            )

        try:
            provider_result = self._get_provider().generate_answer(query, evidence_blocks)
        except QAProviderConfigurationError as exc:
            raise QAServiceError("qa_provider_unavailable", str(exc), 503) from exc
        except QAProviderError as exc:
            raise QAServiceError("qa_provider_failed", str(exc), 503) from exc

        evidence_by_citation = {item.block.citation_id: item for item in prepared_evidence}
        valid_citation_ids = [
            citation_id
            for citation_id in provider_result.cited_citation_ids
            if citation_id in evidence_by_citation
        ]
        valid_citation_id_set = set(evidence_by_citation)

        if (
            provider_result.unsupported
            or not valid_citation_ids
            or self._answer_contains_invalid_inline_citations(
                provider_result.answer,
                valid_citation_id_set,
            )
        ):
            return self._fallback_answer(
                paper_id=retrieval_response.paper_id,
                query=query,
                retrieval_mode=request.retrieval_mode,
                top_k=retrieval_response.top_k,
                evidence_chunks=evidence_chunks,
            )

        citations = [
            Citation(
                citation_id=citation_id,
                chunk_id=evidence_by_citation[citation_id].chunk.chunk_id,
                chunk_index=evidence_by_citation[citation_id].chunk.chunk_index,
                page_start=evidence_by_citation[citation_id].chunk.page_start,
                page_end=evidence_by_citation[citation_id].chunk.page_end,
                section=evidence_by_citation[citation_id].chunk.section,
                quote_preview=evidence_by_citation[citation_id].chunk.text[:220],
            )
            for citation_id in valid_citation_ids
        ]

        return QAAnswer(
            paper_id=retrieval_response.paper_id,
            query=query,
            answer=provider_result.answer,
            unsupported=False,
            citations=citations,
            evidence_chunks=evidence_chunks,
            retrieval_mode=request.retrieval_mode,
            top_k=retrieval_response.top_k,
        )
