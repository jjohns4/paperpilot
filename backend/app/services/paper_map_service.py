"""Bounded Paper Map generation over parsed and embedded paper evidence."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import re
from typing import Any
from uuid import UUID

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.providers.paper_map_provider import (
    PaperMapEvidenceBlock,
    PaperMapProvider,
    PaperMapProviderConfigurationError,
    PaperMapProviderError,
    PaperMapProviderResult,
    PaperMapProviderSection,
    PaperMapProviderSectionItem,
    PaperMapTraceInput,
    get_paper_map_provider,
)
from app.rag.paper_map_prompting import PAPER_MAP_INSUFFICIENT_TEXT
from app.repositories.paper_map_repository import PaperMapRepository
from app.repositories.paper_repository import PaperRepository
from app.schemas.paper import RetrievalRequest, RetrievedChunk
from app.schemas.paper_map import (
    PaperMapCitation,
    PaperMapResponse,
    PaperMapRetrievalTraceItem,
    PaperMapSection,
    PaperMapSectionItem,
)
from app.services.retrieval_service import RetrievalService, RetrievalServiceError


class PaperMapServiceError(ValueError):
    """Structured service error for Paper Map generation and retrieval."""

    def __init__(self, code: str, message: str, status_code: int) -> None:
        super().__init__(message)
        self.code = code
        self.status_code = status_code


@dataclass(frozen=True, slots=True)
class _TraceCandidate:
    """Internal retrieval trace item paired with a retrieved chunk."""

    task_name: str
    query: str
    chunk: RetrievedChunk


@dataclass(frozen=True, slots=True)
class _PreparedEvidence:
    """Selected retrieved chunk paired with bounded provider evidence."""

    chunk: RetrievedChunk
    block: PaperMapEvidenceBlock


class PaperMapService:
    """Generate and retrieve persisted Paper Maps with fixed bounded retrieval steps."""

    RETRIEVAL_TASKS: dict[str, str] = {
        "overview": "abstract introduction summary main idea",
        "research_problem": "research problem motivation challenge limitation of prior work",
        "contributions": "main contributions novelty proposed method",
        "method_pipeline": "method architecture pipeline model components",
        "experiments": "experiments datasets metrics baselines results",
        "limitations": "limitations failure cases future work discussion",
        "reading_path": "abstract method experiments conclusion",
    }

    SECTION_TITLES: dict[str, str] = {
        "one_sentence_summary": "One-sentence summary",
        "research_problem": "Research problem",
        "contributions": "Contributions",
        "method_pipeline": "Method pipeline",
        "experiments": "Experiments",
        "limitations": "Limitations",
        "suggested_reading_path": "Suggested reading path",
    }

    _INLINE_CITATION_PATTERN = re.compile(r"\[\d+\]")

    def __init__(
        self,
        session: Session,
        settings: Settings,
        *,
        retrieval_service: RetrievalService | None = None,
        provider: PaperMapProvider | None = None,
        paper_repository: PaperRepository | None = None,
        paper_map_repository: PaperMapRepository | None = None,
    ) -> None:
        self.session = session
        self.settings = settings
        self.retrieval_service = retrieval_service or RetrievalService(session, settings)
        self.paper_repository = paper_repository or PaperRepository(session)
        self.paper_map_repository = paper_map_repository or PaperMapRepository(session)
        self._provider = provider

    def _get_provider(self) -> PaperMapProvider:
        """Lazily instantiate the configured Paper Map provider."""

        if self._provider is None:
            self._provider = get_paper_map_provider(self.settings)
        return self._provider

    @classmethod
    def _contains_invalid_inline_citations(
        cls,
        text: str,
        valid_citation_ids: set[str],
    ) -> bool:
        """Return whether text contains unsupported inline citation markers."""

        inline_citations = set(cls._INLINE_CITATION_PATTERN.findall(text))
        return any(citation_id not in valid_citation_ids for citation_id in inline_citations)

    @staticmethod
    def _deduplicate_citation_ids(citation_ids: list[str]) -> list[str]:
        """Preserve citation id order while removing duplicates."""

        seen: set[str] = set()
        ordered: list[str] = []
        for citation_id in citation_ids:
            if citation_id in seen:
                continue
            seen.add(citation_id)
            ordered.append(citation_id)
        return ordered

    @classmethod
    def _insufficient_item(cls) -> PaperMapSectionItem:
        """Return a conservative unsupported Paper Map item."""

        return PaperMapSectionItem(
            text=PAPER_MAP_INSUFFICIENT_TEXT,
            citation_ids=[],
        )

    @classmethod
    def _insufficient_section(cls, title: str) -> PaperMapSection:
        """Return a conservative unsupported Paper Map section."""

        return PaperMapSection(
            title=title,
            summary=PAPER_MAP_INSUFFICIENT_TEXT,
            items=[],
            citation_ids=[],
        )

    @classmethod
    def _failed_map_payload(cls) -> dict[str, Any]:
        """Return a failed-map payload with evidence-insufficient sections."""

        return {
            "one_sentence_summary": cls._insufficient_section(
                cls.SECTION_TITLES["one_sentence_summary"],
            ).model_dump(),
            "research_problem": cls._insufficient_section(
                cls.SECTION_TITLES["research_problem"],
            ).model_dump(),
            "contributions": cls._insufficient_section(
                cls.SECTION_TITLES["contributions"],
            ).model_dump(),
            "method_pipeline": cls._insufficient_section(
                cls.SECTION_TITLES["method_pipeline"],
            ).model_dump(),
            "experiments": cls._insufficient_section(
                cls.SECTION_TITLES["experiments"],
            ).model_dump(),
            "limitations": cls._insufficient_section(
                cls.SECTION_TITLES["limitations"],
            ).model_dump(),
            "suggested_reading_path": cls._insufficient_section(
                cls.SECTION_TITLES["suggested_reading_path"],
            ).model_dump(),
            "key_terms": [],
            "citations": [],
        }

    def _build_response(
        self,
        *,
        paper_id: UUID,
        status: str,
        map_json: dict[str, Any],
        retrieval_trace: list[PaperMapRetrievalTraceItem],
        generated_at: datetime | None,
    ) -> PaperMapResponse:
        """Build a Paper Map response from persisted or generated payloads."""

        return PaperMapResponse.model_validate(
            {
                "paper_id": paper_id,
                "status": status,
                **map_json,
                "retrieval_trace": [item.model_dump() for item in retrieval_trace],
                "generated_at": generated_at,
            }
        )

    @staticmethod
    def _load_persisted_retrieval_trace(
        retrieval_trace_json: object,
    ) -> list[PaperMapRetrievalTraceItem]:
        """Safely rebuild persisted retrieval trace items from stored JSON."""

        if not isinstance(retrieval_trace_json, list):
            raise PaperMapServiceError(
                "paper_map_persistence_invalid",
                "Stored Paper Map retrieval trace is invalid.",
                500,
            )

        try:
            return [
                PaperMapRetrievalTraceItem.model_validate(item)
                for item in retrieval_trace_json
            ]
        except ValidationError as exc:
            raise PaperMapServiceError(
                "paper_map_persistence_invalid",
                "Stored Paper Map retrieval trace is invalid.",
                500,
            ) from exc

    def _build_trace_inputs(
        self,
        trace_candidates: list[_TraceCandidate],
        evidence_by_chunk_id: dict[UUID, _PreparedEvidence],
    ) -> list[PaperMapRetrievalTraceItem]:
        """Build response/provider retrieval trace items."""

        trace_items: list[PaperMapRetrievalTraceItem] = []
        for candidate in trace_candidates:
            prepared = evidence_by_chunk_id.get(candidate.chunk.chunk_id)
            trace_items.append(
                PaperMapRetrievalTraceItem(
                    task_name=candidate.task_name,
                    query=candidate.query,
                    chunk_id=candidate.chunk.chunk_id,
                    chunk_index=candidate.chunk.chunk_index,
                    page_start=candidate.chunk.page_start,
                    page_end=candidate.chunk.page_end,
                    section=candidate.chunk.section,
                    rank=candidate.chunk.rank,
                    selected_for_map=prepared is not None,
                    citation_id=prepared.block.citation_id if prepared else None,
                    final_score=candidate.chunk.final_score,
                    vector_score=candidate.chunk.vector_score,
                    lexical_score=candidate.chunk.lexical_score,
                )
            )
        return trace_items

    def _prepare_evidence(
        self,
        trace_candidates: list[_TraceCandidate],
    ) -> list[_PreparedEvidence]:
        """Select unique evidence chunks under chunk-count and char limits."""

        prepared: list[_PreparedEvidence] = []
        seen_chunk_ids: set[UUID] = set()
        total_chars = 0

        for candidate in trace_candidates:
            chunk = candidate.chunk
            if chunk.chunk_id in seen_chunk_ids:
                continue
            if len(prepared) >= self.settings.paper_map_max_evidence_chunks:
                break

            remaining_chars = self.settings.paper_map_max_context_chars - total_chars
            if remaining_chars <= 0:
                break

            block_text = chunk.text[:remaining_chars]
            if not block_text:
                break

            citation_id = f"[{len(prepared) + 1}]"
            prepared.append(
                _PreparedEvidence(
                    chunk=chunk,
                    block=PaperMapEvidenceBlock(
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
            seen_chunk_ids.add(chunk.chunk_id)
            total_chars += len(block_text)

            if total_chars >= self.settings.paper_map_max_context_chars:
                break

        return prepared

    def _run_retrieval_plan(self, paper_id: UUID) -> list[_TraceCandidate]:
        """Run the fixed bounded retrieval plan for Paper Map generation."""

        trace_candidates: list[_TraceCandidate] = []
        for task_name, query in self.RETRIEVAL_TASKS.items():
            try:
                response = self.retrieval_service.search(
                    paper_id,
                    RetrievalRequest(
                        query=query,
                        top_k=self.settings.paper_map_top_k_per_query,
                        mode=self.settings.paper_map_retrieval_mode,
                    ),
                )
            except RetrievalServiceError as exc:
                raise PaperMapServiceError(exc.code, str(exc), exc.status_code) from exc

            for chunk in response.chunks:
                trace_candidates.append(
                    _TraceCandidate(
                        task_name=task_name,
                        query=query,
                        chunk=chunk,
                    )
                )
        return trace_candidates

    def _sanitize_item(
        self,
        item: PaperMapProviderSectionItem,
        valid_citation_ids: set[str],
    ) -> PaperMapSectionItem:
        """Filter item citations and remove unsupported inline markers conservatively."""

        citation_ids = self._deduplicate_citation_ids(
            [citation_id for citation_id in item.citation_ids if citation_id in valid_citation_ids]
        )
        if (
            not citation_ids
            or self._contains_invalid_inline_citations(item.text, valid_citation_ids)
        ):
            return self._insufficient_item()

        return PaperMapSectionItem(
            text=item.text,
            citation_ids=citation_ids,
        )

    def _sanitize_section(
        self,
        section: PaperMapProviderSection,
        valid_citation_ids: set[str],
    ) -> PaperMapSection:
        """Filter section citations and mark unsupported text conservatively."""

        items = [self._sanitize_item(item, valid_citation_ids) for item in section.items]
        item_citation_ids = self._deduplicate_citation_ids(
            [
                citation_id
                for item in items
                for citation_id in item.citation_ids
            ]
        )
        summary_citation_ids = self._deduplicate_citation_ids(
            [
                citation_id
                for citation_id in section.citation_ids
                if citation_id in valid_citation_ids
            ]
        )
        summary_has_invalid_markers = self._contains_invalid_inline_citations(
            section.summary,
            valid_citation_ids,
        )
        combined_citation_ids = self._deduplicate_citation_ids(
            summary_citation_ids + item_citation_ids,
        )

        if not summary_citation_ids or summary_has_invalid_markers:
            summary_text = PAPER_MAP_INSUFFICIENT_TEXT
        else:
            summary_text = section.summary

        if not combined_citation_ids:
            return self._insufficient_section(section.title)

        return PaperMapSection(
            title=section.title,
            summary=summary_text,
            items=items,
            citation_ids=combined_citation_ids,
        )

    def _sanitize_key_terms(
        self,
        key_terms: list[PaperMapProviderSectionItem],
        valid_citation_ids: set[str],
    ) -> list[PaperMapSectionItem]:
        """Filter key terms to supported evidence-backed items only."""

        sanitized: list[PaperMapSectionItem] = []
        for item in key_terms:
            filtered = self._sanitize_item(item, valid_citation_ids)
            if not filtered.citation_ids:
                continue
            sanitized.append(filtered)
        return sanitized

    def _build_citations(
        self,
        prepared_evidence: list[_PreparedEvidence],
    ) -> list[PaperMapCitation]:
        """Build citation metadata only from selected retrieved evidence."""

        return [
            PaperMapCitation(
                citation_id=item.block.citation_id,
                chunk_id=item.chunk.chunk_id,
                chunk_index=item.chunk.chunk_index,
                page_start=item.chunk.page_start,
                page_end=item.chunk.page_end,
                section=item.chunk.section,
                quote_preview=item.chunk.text[:220],
            )
            for item in prepared_evidence
        ]

    def _response_payload_from_provider_result(
        self,
        provider_result: PaperMapProviderResult,
        prepared_evidence: list[_PreparedEvidence],
        retrieval_trace: list[PaperMapRetrievalTraceItem],
    ) -> dict[str, Any]:
        """Convert provider output into a filtered persisted response payload."""

        valid_citation_ids = {item.block.citation_id for item in prepared_evidence}

        one_sentence_summary = self._sanitize_section(
            provider_result.one_sentence_summary,
            valid_citation_ids,
        )
        research_problem = self._sanitize_section(
            provider_result.research_problem,
            valid_citation_ids,
        )
        contributions = self._sanitize_section(
            provider_result.contributions,
            valid_citation_ids,
        )
        method_pipeline = self._sanitize_section(
            provider_result.method_pipeline,
            valid_citation_ids,
        )
        experiments = self._sanitize_section(
            provider_result.experiments,
            valid_citation_ids,
        )
        limitations = self._sanitize_section(
            provider_result.limitations,
            valid_citation_ids,
        )
        suggested_reading_path = self._sanitize_section(
            provider_result.suggested_reading_path,
            valid_citation_ids,
        )
        key_terms = self._sanitize_key_terms(provider_result.key_terms, valid_citation_ids)
        citations = self._build_citations(prepared_evidence)

        return {
            "one_sentence_summary": one_sentence_summary.model_dump(mode="json"),
            "research_problem": research_problem.model_dump(mode="json"),
            "contributions": contributions.model_dump(mode="json"),
            "method_pipeline": method_pipeline.model_dump(mode="json"),
            "experiments": experiments.model_dump(mode="json"),
            "limitations": limitations.model_dump(mode="json"),
            "suggested_reading_path": suggested_reading_path.model_dump(mode="json"),
            "key_terms": [item.model_dump(mode="json") for item in key_terms],
            "citations": [citation.model_dump(mode="json") for citation in citations],
            "retrieval_trace": [item.model_dump(mode="json") for item in retrieval_trace],
        }

    def get_paper_map(self, paper_id: UUID) -> PaperMapResponse:
        """Return a stored Paper Map if present."""

        paper = self.paper_repository.get_paper(paper_id)
        if paper is None:
            raise PaperMapServiceError(
                "paper_not_found",
                f"Paper {paper_id} was not found.",
                404,
            )

        record = self.paper_map_repository.get_by_paper_id(paper_id)
        if record is None:
            raise PaperMapServiceError(
                "paper_map_not_found",
                f"Paper Map for paper {paper_id} has not been generated yet.",
                404,
            )

        retrieval_trace = self._load_persisted_retrieval_trace(record.retrieval_trace_json)
        return self._build_response(
            paper_id=paper_id,
            status=record.status,
            map_json=record.map_json,
            retrieval_trace=retrieval_trace,
            generated_at=record.generated_at,
        )

    def generate(self, paper_id: UUID) -> PaperMapResponse:
        """Run the bounded Paper Map workflow and persist the result."""

        paper = self.paper_repository.get_paper(paper_id)
        if paper is None:
            raise PaperMapServiceError(
                "paper_not_found",
                f"Paper {paper_id} was not found.",
                404,
            )

        if paper.status != "ready":
            raise PaperMapServiceError(
                "paper_not_ready",
                "Paper parsing must be ready before Paper Map generation can run.",
                409,
            )

        if (
            self.settings.paper_map_retrieval_mode in {"hybrid", "vector"}
            and paper.embedding_status != "ready"
        ):
            raise PaperMapServiceError(
                "paper_embeddings_not_ready",
                "Paper embeddings must be ready before Paper Map generation can run in hybrid or vector mode.",
                409,
            )

        trace_candidates = self._run_retrieval_plan(paper_id)
        prepared_evidence = self._prepare_evidence(trace_candidates)
        evidence_by_chunk_id = {
            item.chunk.chunk_id: item for item in prepared_evidence
        }
        retrieval_trace = self._build_trace_inputs(trace_candidates, evidence_by_chunk_id)
        provider_name = self.settings.paper_map_provider

        if not prepared_evidence:
            generated_at = datetime.now(timezone.utc)
            payload = self._failed_map_payload()
            record = self.paper_map_repository.upsert_failed(
                paper_id=paper_id,
                map_json=payload,
                retrieval_trace_json=[item.model_dump(mode="json") for item in retrieval_trace],
                provider=provider_name,
                model=None,
                error_message="No evidence chunks were available for Paper Map generation.",
                generated_at=generated_at,
            )
            return self._build_response(
                paper_id=paper_id,
                status=record.status,
                map_json=record.map_json,
                retrieval_trace=retrieval_trace,
                generated_at=record.generated_at,
            )

        provider = None
        try:
            provider = self._get_provider()
            provider_result = provider.generate_map(
                paper_id=str(paper_id),
                evidence_blocks=[item.block for item in prepared_evidence],
                retrieval_trace=[
                    PaperMapTraceInput(**item.model_dump()) for item in retrieval_trace
                ],
                section_titles=self.SECTION_TITLES,
            )
        except PaperMapProviderConfigurationError as exc:
            self.paper_map_repository.upsert_failed(
                paper_id=paper_id,
                map_json=self._failed_map_payload(),
                retrieval_trace_json=[item.model_dump(mode="json") for item in retrieval_trace],
                provider=provider_name,
                model=None,
                error_message=str(exc),
            )
            raise PaperMapServiceError(
                "paper_map_provider_unavailable",
                str(exc),
                503,
            ) from exc
        except PaperMapProviderError as exc:
            self.paper_map_repository.upsert_failed(
                paper_id=paper_id,
                map_json=self._failed_map_payload(),
                retrieval_trace_json=[item.model_dump(mode="json") for item in retrieval_trace],
                provider=provider_name,
                model=getattr(provider, "model_name", None),
                error_message=str(exc),
            )
            raise PaperMapServiceError(
                "paper_map_generation_failed",
                str(exc),
                500,
            ) from exc

        payload = self._response_payload_from_provider_result(
            provider_result,
            prepared_evidence,
            retrieval_trace,
        )
        generated_at = datetime.now(timezone.utc)
        record = self.paper_map_repository.upsert_generated_map(
            paper_id=paper_id,
            map_json={
                key: value
                for key, value in payload.items()
                if key != "retrieval_trace"
            },
            retrieval_trace_json=[item.model_dump(mode="json") for item in retrieval_trace],
            provider=provider_name,
            model=getattr(provider, "model_name", None),
            generated_at=generated_at,
        )
        return self._build_response(
            paper_id=paper_id,
            status=record.status,
            map_json=record.map_json,
            retrieval_trace=retrieval_trace,
            generated_at=record.generated_at,
        )
