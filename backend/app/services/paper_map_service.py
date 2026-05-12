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
    get_paper_map_provider,
)
from app.rag.paper_map_prompting import (
    PAPER_MAP_INSUFFICIENT_TEXT,
    PAPER_MAP_SECTION_KEYS,
    PaperMapSectionEvidenceBundle,
    PaperMapSectionSpec,
    get_paper_map_section_specs,
)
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

    section_key: str
    query: str
    query_index: int
    chunk: RetrievedChunk


@dataclass(frozen=True, slots=True)
class _PreparedEvidence:
    """Selected retrieved chunk paired with bounded provider evidence."""

    chunk: RetrievedChunk
    block: PaperMapEvidenceBlock


@dataclass(frozen=True, slots=True)
class _PreparedSectionBundle:
    """Selected evidence for one reading-structure section."""

    spec: PaperMapSectionSpec
    evidence_blocks: list[PaperMapEvidenceBlock]


class PaperMapService:
    """Generate and retrieve persisted Paper Maps with fixed bounded retrieval steps."""

    SECTION_SPECS: tuple[PaperMapSectionSpec, ...] = get_paper_map_section_specs()
    SECTION_SPECS_BY_KEY: dict[str, PaperMapSectionSpec] = {
        spec.section_key: spec for spec in SECTION_SPECS
    }
    LEGACY_RETRIEVAL_TASKS: dict[str, str] = {
        "overview": SECTION_SPECS[0].query_templates[0],
        "research_problem": SECTION_SPECS[1].query_templates[0],
        "contributions": SECTION_SPECS[2].query_templates[0],
        "method_pipeline": SECTION_SPECS[3].query_templates[0],
        "experiments": SECTION_SPECS[4].query_templates[0],
        "limitations": SECTION_SPECS[5].query_templates[0],
        "reading_path": SECTION_SPECS[6].query_templates[0],
    }

    SECTION_TITLES: dict[str, str] = {
        spec.response_key: spec.section_title for spec in SECTION_SPECS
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
    def _failed_map_payload(cls, failure_reason_code: str) -> dict[str, Any]:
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
            "failure_reason_code": failure_reason_code,
        }

    def _build_response(
        self,
        *,
        paper_id: UUID,
        status: str,
        map_json: dict[str, Any],
        retrieval_trace: list[PaperMapRetrievalTraceItem],
        generated_at: datetime | None,
        provider: str | None = None,
        model: str | None = None,
        error_message: str | None = None,
    ) -> PaperMapResponse:
        """Build a Paper Map response from persisted or generated payloads."""

        return PaperMapResponse.model_validate(
            {
                "paper_id": paper_id,
                "status": status,
                "provider": provider,
                "model": model,
                **map_json,
                "retrieval_trace": [item.model_dump() for item in retrieval_trace],
                "error_message": error_message,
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
                    task_name=candidate.section_key,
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

    @staticmethod
    def _dump_retrieval_trace_json(
        retrieval_trace: list[PaperMapRetrievalTraceItem],
    ) -> list[dict[str, Any]]:
        """Persist retrieval trace items with section provenance metadata."""

        trace_json: list[dict[str, Any]] = []
        for item in retrieval_trace:
            payload = item.model_dump(mode="json")
            payload["section_key"] = item.task_name
            trace_json.append(payload)
        return trace_json

    @staticmethod
    def _rank_section_candidates(
        trace_candidates: list[_TraceCandidate],
    ) -> list[_TraceCandidate]:
        """Rank candidates within one section by relevance and retrieval order."""

        return sorted(
            trace_candidates,
            key=lambda candidate: (
                -candidate.chunk.final_score,
                candidate.query_index,
                candidate.chunk.rank,
                candidate.chunk.chunk_index,
                str(candidate.chunk.chunk_id),
            ),
        )

    def _prepare_section_bundles(
        self,
        trace_candidates_by_section: dict[str, list[_TraceCandidate]],
    ) -> tuple[
        list[_PreparedEvidence],
        dict[UUID, _PreparedEvidence],
        list[_PreparedSectionBundle],
    ]:
        """Select evidence per section and keep a global citation order."""

        prepared_evidence: list[_PreparedEvidence] = []
        prepared_by_chunk_id: dict[UUID, _PreparedEvidence] = {}
        total_chars = 0
        section_bundles: list[_PreparedSectionBundle] = []

        for spec in self.SECTION_SPECS:
            selected_blocks: list[PaperMapEvidenceBlock] = []
            section_seen_chunk_ids: set[UUID] = set()
            section_candidates = self._rank_section_candidates(
                trace_candidates_by_section.get(spec.section_key, []),
            )

            for candidate in section_candidates:
                chunk = candidate.chunk
                if chunk.chunk_id in section_seen_chunk_ids:
                    continue
                if len(selected_blocks) >= spec.recommended_evidence_count:
                    break

                prepared = prepared_by_chunk_id.get(chunk.chunk_id)
                if prepared is None:
                    if len(prepared_evidence) >= self.settings.paper_map_max_evidence_chunks:
                        continue
                    remaining_chars = self.settings.paper_map_max_context_chars - total_chars
                    if remaining_chars <= 0:
                        continue

                    block_text = chunk.text[:remaining_chars]
                    if not block_text:
                        continue

                    prepared = _PreparedEvidence(
                        chunk=chunk,
                        block=PaperMapEvidenceBlock(
                            citation_id=f"[{len(prepared_evidence) + 1}]",
                            chunk_id=str(chunk.chunk_id),
                            chunk_index=chunk.chunk_index,
                            page_start=chunk.page_start,
                            page_end=chunk.page_end,
                            section=chunk.section,
                            text=block_text,
                        ),
                    )
                    prepared_evidence.append(prepared)
                    prepared_by_chunk_id[chunk.chunk_id] = prepared
                    total_chars += len(block_text)

                selected_blocks.append(prepared.block)
                section_seen_chunk_ids.add(chunk.chunk_id)

                if total_chars >= self.settings.paper_map_max_context_chars:
                    continue

            section_bundles.append(
                _PreparedSectionBundle(
                    spec=spec,
                    evidence_blocks=selected_blocks,
                )
            )

        return prepared_evidence, prepared_by_chunk_id, section_bundles

    def _run_retrieval_plan(
        self,
        paper_id: UUID,
    ) -> dict[str, list[_TraceCandidate]]:
        """Run the bounded retrieval plan for each Paper Map section."""

        trace_candidates_by_section: dict[str, list[_TraceCandidate]] = {
            spec.section_key: [] for spec in self.SECTION_SPECS
        }
        for spec in self.SECTION_SPECS:
            for query_index, query in enumerate(spec.query_templates):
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
                    trace_candidates_by_section[spec.section_key].append(
                        _TraceCandidate(
                            section_key=spec.section_key,
                            query=query,
                            query_index=query_index,
                            chunk=chunk,
                        )
                    )
        return trace_candidates_by_section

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

    @staticmethod
    def _serialize_section_bundles(
        section_bundles: list[_PreparedSectionBundle],
    ) -> list[PaperMapSectionEvidenceBundle]:
        """Convert runtime section bundles into provider-facing bundles."""

        return [
            PaperMapSectionEvidenceBundle(
                section_key=bundle.spec.section_key,
                response_key=bundle.spec.response_key,
                section_title=bundle.spec.section_title,
                question=bundle.spec.question,
                query_family=bundle.spec.query_templates,
                evidence_blocks=bundle.evidence_blocks,
                recommended_evidence_count=bundle.spec.recommended_evidence_count,
                allow_insufficient=bundle.spec.allow_insufficient,
            )
            for bundle in section_bundles
        ]

    def _response_payload_from_provider_result(
        self,
        provider_result: PaperMapProviderResult,
        prepared_evidence: list[_PreparedEvidence],
        retrieval_trace: list[PaperMapRetrievalTraceItem],
        section_bundles: list[PaperMapSectionEvidenceBundle],
    ) -> dict[str, Any]:
        """Convert provider output into a filtered persisted response payload."""

        valid_citation_ids = {item.block.citation_id for item in prepared_evidence}
        sections_by_response_key: dict[str, PaperMapSection] = {}
        for bundle in section_bundles:
            provider_section = getattr(provider_result, bundle.response_key)
            section_valid_citation_ids = {
                block.citation_id for block in bundle.evidence_blocks
            }
            sections_by_response_key[bundle.response_key] = self._sanitize_section(
                provider_section,
                section_valid_citation_ids,
            )

        key_terms = self._sanitize_key_terms(provider_result.key_terms, valid_citation_ids)
        citations = self._build_citations(prepared_evidence)

        return {
            "one_sentence_summary": sections_by_response_key["one_sentence_summary"].model_dump(
                mode="json"
            ),
            "research_problem": sections_by_response_key["research_problem"].model_dump(mode="json"),
            "contributions": sections_by_response_key["contributions"].model_dump(mode="json"),
            "method_pipeline": sections_by_response_key["method_pipeline"].model_dump(mode="json"),
            "experiments": sections_by_response_key["experiments"].model_dump(mode="json"),
            "limitations": sections_by_response_key["limitations"].model_dump(mode="json"),
            "suggested_reading_path": sections_by_response_key[
                "suggested_reading_path"
            ].model_dump(mode="json"),
            "key_terms": [item.model_dump(mode="json") for item in key_terms],
            "citations": [citation.model_dump(mode="json") for citation in citations],
            "retrieval_trace": [item.model_dump(mode="json") for item in retrieval_trace],
        }

    @staticmethod
    def _payload_has_grounded_sections(payload: dict[str, Any]) -> bool:
        """Return whether the sanitized Paper Map still contains grounded section content."""

        for section_key in PAPER_MAP_SECTION_KEYS:
            section_payload = payload.get(section_key)
            if not isinstance(section_payload, dict):
                continue
            if (
                section_payload.get("summary") != PAPER_MAP_INSUFFICIENT_TEXT
                and section_payload.get("citation_ids")
            ):
                return True
            raw_items = section_payload.get("items", [])
            if any(
                isinstance(item, dict) and item.get("citation_ids")
                for item in raw_items
            ):
                return True
        return False

    @staticmethod
    def _provider_failure_code(message: str) -> str:
        lowered = message.lower()
        if (
            "invalid json" in lowered
            or "invalid section payload" in lowered
            or "invalid key_terms" in lowered
            or "invalid citation ids" in lowered
        ):
            return "provider_format_failed"
        return "provider_generation_failed"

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
            provider=getattr(record, "provider", None),
            model=getattr(record, "model", None),
            error_message=getattr(record, "error_message", None),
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

        trace_candidates_by_section = self._run_retrieval_plan(paper_id)
        (
            prepared_evidence,
            evidence_by_chunk_id,
            section_bundles_runtime,
        ) = self._prepare_section_bundles(trace_candidates_by_section)
        trace_candidates = [
            candidate
            for candidates in trace_candidates_by_section.values()
            for candidate in candidates
        ]
        retrieval_trace = self._build_trace_inputs(trace_candidates, evidence_by_chunk_id)
        retrieval_trace_json = self._dump_retrieval_trace_json(retrieval_trace)
        section_bundles = self._serialize_section_bundles(section_bundles_runtime)
        provider_name = self.settings.paper_map_provider

        if not prepared_evidence:
            generated_at = datetime.now(timezone.utc)
            error_message = "未找到可用于生成论文地图的证据片段。"
            payload = self._failed_map_payload("retrieval_no_evidence")
            record = self.paper_map_repository.upsert_failed(
                paper_id=paper_id,
                map_json=payload,
                retrieval_trace_json=retrieval_trace_json,
                provider=provider_name,
                model=None,
                error_message=error_message,
                generated_at=generated_at,
            )
            return self._build_response(
                paper_id=paper_id,
                status=record.status,
                map_json=record.map_json,
                retrieval_trace=retrieval_trace,
                generated_at=record.generated_at,
                provider=record.provider,
                model=record.model,
                error_message=record.error_message,
            )

        provider = None
        try:
            provider = self._get_provider()
            provider_result = provider.generate_map(
                paper_id=str(paper_id),
                section_bundles=section_bundles,
            )
        except PaperMapProviderConfigurationError as exc:
            self.paper_map_repository.upsert_failed(
                paper_id=paper_id,
                map_json=self._failed_map_payload("provider_unavailable"),
                retrieval_trace_json=retrieval_trace_json,
                provider=provider_name,
                model=None,
                error_message=str(exc),
            )
            raise PaperMapServiceError(
                "provider_unavailable",
                str(exc),
                503,
            ) from exc
        except PaperMapProviderError as exc:
            error_code = self._provider_failure_code(str(exc))
            self.paper_map_repository.upsert_failed(
                paper_id=paper_id,
                map_json=self._failed_map_payload(error_code),
                retrieval_trace_json=retrieval_trace_json,
                provider=provider_name,
                model=getattr(provider, "model_name", None),
                error_message=str(exc),
            )
            raise PaperMapServiceError(
                error_code,
                str(exc),
                500,
            ) from exc

        payload = self._response_payload_from_provider_result(
            provider_result,
            prepared_evidence,
            retrieval_trace,
            section_bundles,
        )
        provider_model = getattr(provider, "model_name", None)
        if not self._payload_has_grounded_sections(payload):
            generated_at = datetime.now(timezone.utc)
            error_message = "论文地图输出未通过证据校验。"
            record = self.paper_map_repository.upsert_failed(
                paper_id=paper_id,
                map_json=self._failed_map_payload("citation_validation_failed"),
                retrieval_trace_json=retrieval_trace_json,
                provider=provider_name,
                model=provider_model,
                error_message=error_message,
                generated_at=generated_at,
            )
            return self._build_response(
                paper_id=paper_id,
                status=record.status,
                map_json=record.map_json,
                retrieval_trace=retrieval_trace,
                generated_at=record.generated_at,
                provider=record.provider,
                model=record.model,
                error_message=record.error_message,
            )

        generated_at = datetime.now(timezone.utc)
        record = self.paper_map_repository.upsert_generated_map(
            paper_id=paper_id,
            map_json={
                key: value
                for key, value in payload.items()
                if key != "retrieval_trace"
            },
            retrieval_trace_json=retrieval_trace_json,
            provider=provider_name,
            model=provider_model,
            generated_at=generated_at,
        )
        return self._build_response(
            paper_id=paper_id,
            status=record.status,
            map_json=record.map_json,
            retrieval_trace=retrieval_trace,
            generated_at=record.generated_at,
            provider=record.provider,
            model=record.model,
            error_message=record.error_message,
        )
