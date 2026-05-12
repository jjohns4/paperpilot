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
from app.rag.evidence_display import (
    build_evidence_excerpt,
    clean_section_label,
    format_page_label,
)
from app.rag.qa_prompting import UNSUPPORTED_ANSWER_TEXT
from app.schemas.paper import (
    QACitationPreview,
    QAAnswer,
    QAEvidencePreview,
    QARequest,
    RetrievedChunk,
    RetrievalRequest,
)
from app.services.retrieval_service import RetrievalService, RetrievalServiceError

RETRIEVAL_NO_EVIDENCE_TEXT = UNSUPPORTED_ANSWER_TEXT
CITATION_VALIDATION_FAILED_TEXT = "模型回答未通过引用校验，请重试或查看证据详情。"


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
    _CITATION_EXCERPT_MAX_CHARS = 360
    _EVIDENCE_EXCERPT_MAX_CHARS = 440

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

    def _unsupported_answer(
        self,
        paper_id: UUID,
        query: str,
        retrieval_mode: str,
        top_k: int,
        evidence_chunks: list[QAEvidencePreview],
        *,
        answer_text: str,
        reason_code: str,
        provider: QAProvider | None = None,
    ) -> QAAnswer:
        """Build a consistent unsupported QA response with machine-readable reason codes."""

        provider_name = None
        model_name = None
        if provider is not None:
            provider_name = getattr(self.settings, "qa_provider", None)
            model_name = getattr(provider, "model_name", None)

        return QAAnswer(
            paper_id=paper_id,
            query=query,
            answer=answer_text,
            unsupported=True,
            reason_code=reason_code,
            provider=provider_name,
            model=model_name,
            citations=[],
            evidence_chunks=evidence_chunks,
            retrieval_mode=retrieval_mode,
            top_k=top_k,
        )

    def _build_display_evidence_chunks(
        self,
        prepared_evidence: list[_PreparedEvidence],
    ) -> list[QAEvidencePreview]:
        """Build readable evidence cards for QA responses without changing the source text."""

        display_chunks: list[QAEvidencePreview] = []
        for item in prepared_evidence:
            display_chunks.append(
                QAEvidencePreview(
                    citation_id=item.block.citation_id,
                    page_start=item.block.page_start,
                    page_end=item.block.page_end,
                    page_label=format_page_label(item.block.page_start, item.block.page_end),
                    section=clean_section_label(item.block.section),
                    text=build_evidence_excerpt(
                        item.block.text,
                        max_chars=self._EVIDENCE_EXCERPT_MAX_CHARS,
                    ),
                )
            )
        return display_chunks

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
            return self._unsupported_answer(
                paper_id=retrieval_response.paper_id,
                query=query,
                retrieval_mode=request.retrieval_mode,
                top_k=retrieval_response.top_k,
                evidence_chunks=[],
                answer_text=RETRIEVAL_NO_EVIDENCE_TEXT,
                reason_code="retrieval_no_evidence",
            )

        prepared_evidence = self._limit_evidence(retrieval_response.chunks)
        evidence_chunks = self._build_display_evidence_chunks(prepared_evidence)
        evidence_blocks = [item.block for item in prepared_evidence]

        if not evidence_blocks:
            return self._unsupported_answer(
                paper_id=retrieval_response.paper_id,
                query=query,
                retrieval_mode=request.retrieval_mode,
                top_k=retrieval_response.top_k,
                evidence_chunks=[],
                answer_text=RETRIEVAL_NO_EVIDENCE_TEXT,
                reason_code="retrieval_no_evidence",
            )

        provider: QAProvider | None = None
        try:
            provider = self._get_provider()
            provider_result = provider.generate_answer(query, evidence_blocks)
        except QAProviderConfigurationError as exc:
            raise QAServiceError("provider_unavailable", str(exc), 503) from exc
        except QAProviderError as exc:
            raise QAServiceError("provider_generation_failed", str(exc), 503) from exc

        evidence_by_citation = {item.block.citation_id: item for item in prepared_evidence}
        valid_citation_ids = [
            citation_id
            for citation_id in provider_result.cited_citation_ids
            if citation_id in evidence_by_citation
        ]
        valid_citation_id_set = set(evidence_by_citation)

        if provider_result.unsupported:
            return self._unsupported_answer(
                paper_id=retrieval_response.paper_id,
                query=query,
                retrieval_mode=request.retrieval_mode,
                top_k=retrieval_response.top_k,
                evidence_chunks=evidence_chunks,
                answer_text=UNSUPPORTED_ANSWER_TEXT,
                reason_code="unsupported_by_paper_evidence",
                provider=provider,
            )

        if (
            not valid_citation_ids
            or self._answer_contains_invalid_inline_citations(
                provider_result.answer,
                valid_citation_id_set,
            )
        ):
            return self._unsupported_answer(
                paper_id=retrieval_response.paper_id,
                query=query,
                retrieval_mode=request.retrieval_mode,
                top_k=retrieval_response.top_k,
                evidence_chunks=evidence_chunks,
                answer_text=CITATION_VALIDATION_FAILED_TEXT,
                reason_code="citation_validation_failed",
                provider=provider,
            )

        citations = [
            QACitationPreview(
                citation_id=citation_id,
                page_start=evidence_by_citation[citation_id].chunk.page_start,
                page_end=evidence_by_citation[citation_id].chunk.page_end,
                page_label=format_page_label(
                    evidence_by_citation[citation_id].chunk.page_start,
                    evidence_by_citation[citation_id].chunk.page_end,
                ),
                section=clean_section_label(evidence_by_citation[citation_id].chunk.section),
                quote_preview=build_evidence_excerpt(
                    evidence_by_citation[citation_id].block.text,
                    max_chars=self._CITATION_EXCERPT_MAX_CHARS,
                ),
            )
            for citation_id in valid_citation_ids
        ]

        return QAAnswer(
            paper_id=retrieval_response.paper_id,
            query=query,
            answer=provider_result.answer,
            unsupported=False,
            reason_code=None,
            provider=getattr(self.settings, "qa_provider", None),
            model=getattr(provider, "model_name", None),
            citations=citations,
            evidence_chunks=evidence_chunks,
            retrieval_mode=request.retrieval_mode,
            top_k=retrieval_response.top_k,
        )
