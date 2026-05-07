"""Unit tests for bounded Paper Map service behavior."""

from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.providers.paper_map_provider import (
    PaperMapProviderResult,
    PaperMapProviderConfigurationError,
    PaperMapProviderError,
    PaperMapProviderSection,
    PaperMapProviderSectionItem,
)
from app.rag.paper_map_prompting import PAPER_MAP_INSUFFICIENT_TEXT
from app.schemas.paper import RetrievalResponse, RetrievedChunk
from app.services.paper_map_service import PaperMapService, PaperMapServiceError


class _FakePaperRepository:
    def __init__(self, paper) -> None:
        self.paper = paper

    def get_paper(self, _paper_id):
        return self.paper


class _FakePaperMapRepository:
    def __init__(self) -> None:
        self.generated_calls: list[dict] = []
        self.failed_calls: list[dict] = []
        self.record = None

    def get_by_paper_id(self, _paper_id):
        return self.record

    def upsert_generated_map(self, **kwargs):
        self.generated_calls.append(kwargs)
        self.record = SimpleNamespace(
            status="generated",
            map_json=kwargs["map_json"],
            retrieval_trace_json=kwargs["retrieval_trace_json"],
            generated_at=kwargs["generated_at"],
        )
        return self.record

    def upsert_failed(self, **kwargs):
        self.failed_calls.append(kwargs)
        self.record = SimpleNamespace(
            status="failed",
            map_json=kwargs["map_json"],
            retrieval_trace_json=kwargs["retrieval_trace_json"],
            generated_at=kwargs.get("generated_at"),
        )
        return self.record


class _FakeRetrievalService:
    def __init__(self, responses_by_query: dict[str, RetrievalResponse]) -> None:
        self.responses_by_query = responses_by_query
        self.calls: list[tuple[object, object]] = []

    def search(self, paper_id, request):
        self.calls.append((paper_id, request))
        return self.responses_by_query.get(
            request.query,
            RetrievalResponse(
                paper_id=paper_id,
                query=request.query,
                mode=request.mode,
                top_k=request.top_k or 3,
                chunks=[],
            ),
        )


class _FixedPaperMapProvider:
    model_name = "mock-paper-map"

    def __init__(self, result: PaperMapProviderResult) -> None:
        self.result = result
        self.calls: list[dict] = []

    def generate_map(self, **kwargs) -> PaperMapProviderResult:
        self.calls.append(kwargs)
        return self.result


class _RaisingPaperMapProvider:
    model_name = "mock-paper-map"

    def __init__(self, error: Exception) -> None:
        self.error = error
        self.calls: list[dict] = []

    def generate_map(self, **kwargs) -> PaperMapProviderResult:
        self.calls.append(kwargs)
        raise self.error


def _make_settings(**overrides):
    base = {
        "paper_map_provider": "mock",
        "paper_map_model": "gpt-5.4-mini",
        "paper_map_retrieval_mode": "hybrid",
        "paper_map_top_k_per_query": 3,
        "paper_map_max_evidence_chunks": 12,
        "paper_map_max_context_chars": 12000,
        "paper_map_temperature": 0.0,
        "paper_map_reasoning_effort": "medium",
    }
    base.update(overrides)
    return SimpleNamespace(**base)


def _make_paper(status: str = "ready", embedding_status: str = "ready"):
    return SimpleNamespace(
        id=uuid4(),
        status=status,
        embedding_status=embedding_status,
    )


def _retrieved_chunk(
    *,
    paper_id,
    chunk_index: int,
    text: str = "retrieved evidence chunk",
    section: str = "Method",
    rank: int = 1,
) -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id=uuid4(),
        paper_id=paper_id,
        chunk_index=chunk_index,
        page_start=1,
        page_end=1,
        section=section,
        text=text,
        char_count=len(text),
        vector_score=0.8,
        lexical_score=0.4,
        final_score=0.9,
        rank=rank,
    )


def _retrieval_response(paper_id, query: str, chunks: list[RetrievedChunk], *, top_k: int = 3):
    return RetrievalResponse(
        paper_id=paper_id,
        query=query,
        mode="hybrid",
        top_k=top_k,
        chunks=chunks,
    )


def _provider_section(title: str, summary: str, citation_ids: list[str], items: list[tuple[str, list[str]]] | None = None):
    return PaperMapProviderSection(
        title=title,
        summary=summary,
        items=[
            PaperMapProviderSectionItem(text=text, citation_ids=item_citation_ids)
            for text, item_citation_ids in (items or [])
        ],
        citation_ids=citation_ids,
    )


def _section_payload(title: str, summary: str, citation_ids: list[str], items: list[tuple[str, list[str]]] | None = None):
    section = _provider_section(title, summary, citation_ids, items)
    return {
        "title": section.title,
        "summary": section.summary,
        "items": [
            {"text": item.text, "citation_ids": item.citation_ids}
            for item in section.items
        ],
        "citation_ids": list(section.citation_ids),
    }


def _supported_provider_result() -> PaperMapProviderResult:
    return PaperMapProviderResult(
        one_sentence_summary=_provider_section(
            "One-sentence summary",
            "A grounded paper summary [1].",
            ["[1]"],
        ),
        research_problem=_provider_section(
            "Research problem",
            "The paper addresses a research problem [2].",
            ["[2]"],
        ),
        contributions=_provider_section(
            "Contributions",
            "The paper contributes a bounded workflow [1].",
            ["[1]"],
            items=[("Contribution detail [1].", ["[1]"])],
        ),
        method_pipeline=_provider_section(
            "Method pipeline",
            "The method uses retrieval plus synthesis [1].",
            ["[1]"],
        ),
        experiments=_provider_section(
            "Experiments",
            "Experiments evaluate the approach [2].",
            ["[2]"],
        ),
        limitations=_provider_section(
            "Limitations",
            "Limitations remain evidence-bounded [2].",
            ["[2]"],
        ),
        suggested_reading_path=_provider_section(
            "Suggested reading path",
            "Start from the overview and method sections [1].",
            ["[1]"],
        ),
        key_terms=[PaperMapProviderSectionItem(text="retrieval", citation_ids=["[1]"])],
    )


def _build_service(
    *,
    paper=None,
    settings=None,
    responses_by_query=None,
    provider=None,
    paper_map_repository=None,
):
    paper = paper or _make_paper()
    service = PaperMapService(
        session=SimpleNamespace(),
        settings=settings or _make_settings(),
        retrieval_service=_FakeRetrievalService(responses_by_query or {}),
        provider=provider or _FixedPaperMapProvider(_supported_provider_result()),
        paper_repository=_FakePaperRepository(paper),
        paper_map_repository=paper_map_repository or _FakePaperMapRepository(),
    )
    return service


def test_paper_map_service_rejects_non_ready_paper() -> None:
    service = _build_service(paper=_make_paper(status="parsing"))

    with pytest.raises(PaperMapServiceError) as exc_info:
        service.generate(uuid4())

    assert exc_info.value.code == "paper_not_ready"
    assert exc_info.value.status_code == 409


def test_paper_map_service_rejects_missing_paper_for_generate() -> None:
    service = _build_service(paper=None)
    service.paper_repository = _FakePaperRepository(None)

    with pytest.raises(PaperMapServiceError) as exc_info:
        service.generate(uuid4())

    assert exc_info.value.code == "paper_not_found"
    assert exc_info.value.status_code == 404


def test_paper_map_service_rejects_embedding_not_ready_for_hybrid_mode() -> None:
    service = _build_service(paper=_make_paper(embedding_status="not_started"))

    with pytest.raises(PaperMapServiceError) as exc_info:
        service.generate(uuid4())

    assert exc_info.value.code == "paper_embeddings_not_ready"
    assert exc_info.value.status_code == 409


def test_paper_map_service_allows_lexical_mode_without_ready_embeddings() -> None:
    paper = _make_paper(embedding_status="not_started")
    provider = _FixedPaperMapProvider(_supported_provider_result())
    service = _build_service(
        paper=paper,
        settings=_make_settings(paper_map_retrieval_mode="lexical"),
        provider=provider,
        responses_by_query={
            PaperMapService.RETRIEVAL_TASKS["overview"]: _retrieval_response(
                paper.id,
                PaperMapService.RETRIEVAL_TASKS["overview"],
                [_retrieved_chunk(paper_id=paper.id, chunk_index=0, text="lexical evidence")],
            )
        },
    )

    response = service.generate(paper.id)

    assert response.status == "generated"
    assert provider.calls


def test_paper_map_service_calls_expected_fixed_retrieval_tasks() -> None:
    paper = _make_paper()
    service = _build_service(paper=paper)

    response = service.generate(paper.id)

    assert response.status == "failed"
    assert [call[1].query for call in service.retrieval_service.calls] == list(
        PaperMapService.RETRIEVAL_TASKS.values()
    )


def test_paper_map_service_deduplicates_evidence_chunks() -> None:
    paper = _make_paper()
    shared_chunk = _retrieved_chunk(paper_id=paper.id, chunk_index=0, text="shared evidence", rank=1)
    service = _build_service(
        paper=paper,
        responses_by_query={
            PaperMapService.RETRIEVAL_TASKS["overview"]: _retrieval_response(
                paper.id,
                PaperMapService.RETRIEVAL_TASKS["overview"],
                [shared_chunk],
            ),
            PaperMapService.RETRIEVAL_TASKS["contributions"]: _retrieval_response(
                paper.id,
                PaperMapService.RETRIEVAL_TASKS["contributions"],
                [shared_chunk],
            ),
        },
    )

    service.generate(paper.id)

    provider_call = service._provider.calls[0]
    assert len(provider_call["evidence_blocks"]) == 1


def test_paper_map_service_respects_max_evidence_chunks() -> None:
    paper = _make_paper()
    chunks = [
        _retrieved_chunk(paper_id=paper.id, chunk_index=index, text=f"chunk {index}", rank=index + 1)
        for index in range(5)
    ]
    service = _build_service(
        paper=paper,
        settings=_make_settings(paper_map_max_evidence_chunks=2),
        responses_by_query={
            PaperMapService.RETRIEVAL_TASKS["overview"]: _retrieval_response(
                paper.id,
                PaperMapService.RETRIEVAL_TASKS["overview"],
                chunks,
            )
        },
    )

    service.generate(paper.id)

    provider_call = service._provider.calls[0]
    assert len(provider_call["evidence_blocks"]) == 2


def test_paper_map_service_respects_max_context_chars_without_mutating_original_chunks() -> None:
    paper = _make_paper()
    first_chunk = _retrieved_chunk(paper_id=paper.id, chunk_index=0, text="A" * 90, rank=1)
    second_chunk = _retrieved_chunk(paper_id=paper.id, chunk_index=1, text="B" * 90, rank=2)
    service = _build_service(
        paper=paper,
        settings=_make_settings(paper_map_max_context_chars=120),
        responses_by_query={
            PaperMapService.RETRIEVAL_TASKS["overview"]: _retrieval_response(
                paper.id,
                PaperMapService.RETRIEVAL_TASKS["overview"],
                [first_chunk, second_chunk],
            )
        },
    )

    response = service.generate(paper.id)

    provider_call = service._provider.calls[0]
    passed_blocks = provider_call["evidence_blocks"]
    assert len(passed_blocks) == 2
    assert sum(len(block.text) for block in passed_blocks) <= 120
    assert len(passed_blocks[1].text) == 30
    assert first_chunk.text == "A" * 90
    assert response.citations[0].quote_preview == "A" * 90


def test_paper_map_service_filters_citations_to_selected_retrieved_chunks() -> None:
    paper = _make_paper()
    chunk = _retrieved_chunk(paper_id=paper.id, chunk_index=0, text="retrieved evidence", rank=1)
    provider = _FixedPaperMapProvider(
        PaperMapProviderResult(
            one_sentence_summary=_provider_section(
                "One-sentence summary",
                "A grounded paper summary [1].",
                ["[1]", "[999]"],
            ),
            research_problem=_provider_section("Research problem", PAPER_MAP_INSUFFICIENT_TEXT, []),
            contributions=_provider_section("Contributions", PAPER_MAP_INSUFFICIENT_TEXT, []),
            method_pipeline=_provider_section("Method pipeline", PAPER_MAP_INSUFFICIENT_TEXT, []),
            experiments=_provider_section("Experiments", PAPER_MAP_INSUFFICIENT_TEXT, []),
            limitations=_provider_section("Limitations", PAPER_MAP_INSUFFICIENT_TEXT, []),
            suggested_reading_path=_provider_section("Suggested reading path", PAPER_MAP_INSUFFICIENT_TEXT, []),
            key_terms=[PaperMapProviderSectionItem(text="retrieval", citation_ids=["[999]", "[1]"])],
        )
    )
    service = _build_service(
        paper=paper,
        provider=provider,
        responses_by_query={
            PaperMapService.RETRIEVAL_TASKS["overview"]: _retrieval_response(
                paper.id,
                PaperMapService.RETRIEVAL_TASKS["overview"],
                [chunk],
            )
        },
    )

    response = service.generate(paper.id)

    assert response.one_sentence_summary.citation_ids == ["[1]"]
    assert response.key_terms[0].citation_ids == ["[1]"]
    assert [citation.citation_id for citation in response.citations] == ["[1]"]


def test_paper_map_service_removes_invalid_inline_citation_markers_conservatively() -> None:
    paper = _make_paper()
    chunk = _retrieved_chunk(paper_id=paper.id, chunk_index=0, text="retrieved evidence", rank=1)
    provider = _FixedPaperMapProvider(
        PaperMapProviderResult(
            one_sentence_summary=_provider_section(
                "One-sentence summary",
                "A grounded paper summary [1] and fake support [999].",
                ["[1]"],
            ),
            research_problem=_provider_section("Research problem", PAPER_MAP_INSUFFICIENT_TEXT, []),
            contributions=_provider_section("Contributions", PAPER_MAP_INSUFFICIENT_TEXT, []),
            method_pipeline=_provider_section("Method pipeline", PAPER_MAP_INSUFFICIENT_TEXT, []),
            experiments=_provider_section("Experiments", PAPER_MAP_INSUFFICIENT_TEXT, []),
            limitations=_provider_section("Limitations", PAPER_MAP_INSUFFICIENT_TEXT, []),
            suggested_reading_path=_provider_section("Suggested reading path", PAPER_MAP_INSUFFICIENT_TEXT, []),
            key_terms=[],
        )
    )
    service = _build_service(
        paper=paper,
        provider=provider,
        responses_by_query={
            PaperMapService.RETRIEVAL_TASKS["overview"]: _retrieval_response(
                paper.id,
                PaperMapService.RETRIEVAL_TASKS["overview"],
                [chunk],
            )
        },
    )

    response = service.generate(paper.id)

    assert response.one_sentence_summary.summary == PAPER_MAP_INSUFFICIENT_TEXT
    assert "[999]" not in response.model_dump_json()


def test_paper_map_service_does_not_expose_raw_embeddings() -> None:
    paper = _make_paper()
    chunk = _retrieved_chunk(paper_id=paper.id, chunk_index=0, text="retrieved evidence", rank=1)
    service = _build_service(
        paper=paper,
        responses_by_query={
            PaperMapService.RETRIEVAL_TASKS["overview"]: _retrieval_response(
                paper.id,
                PaperMapService.RETRIEVAL_TASKS["overview"],
                [chunk],
            )
        },
    )

    response = service.generate(paper.id)
    dumped = response.model_dump()

    assert "embedding" not in dumped
    assert "embedding" not in response.model_dump_json()


def test_paper_map_service_returns_failed_map_when_no_evidence_is_found() -> None:
    paper_map_repository = _FakePaperMapRepository()
    paper = _make_paper()
    provider = _FixedPaperMapProvider(_supported_provider_result())
    service = _build_service(
        paper=paper,
        provider=provider,
        paper_map_repository=paper_map_repository,
    )

    response = service.generate(paper.id)

    assert response.status == "failed"
    assert response.one_sentence_summary.summary == PAPER_MAP_INSUFFICIENT_TEXT
    assert response.citations == []
    assert len(paper_map_repository.failed_calls) == 1
    assert provider.calls == []


def test_paper_map_service_persists_failed_map_and_surfaces_provider_config_errors() -> None:
    paper_map_repository = _FakePaperMapRepository()
    paper = _make_paper()
    service = _build_service(
        paper=paper,
        paper_map_repository=paper_map_repository,
        provider=_RaisingPaperMapProvider(
            PaperMapProviderConfigurationError("PAPER_MAP_PROVIDER is not configured.")
        ),
        responses_by_query={
            PaperMapService.RETRIEVAL_TASKS["overview"]: _retrieval_response(
                paper.id,
                PaperMapService.RETRIEVAL_TASKS["overview"],
                [_retrieved_chunk(paper_id=paper.id, chunk_index=0, text="retrieved evidence")],
            )
        },
    )

    with pytest.raises(PaperMapServiceError) as exc_info:
        service.generate(paper.id)

    assert exc_info.value.code == "paper_map_provider_unavailable"
    assert exc_info.value.status_code == 503
    assert len(paper_map_repository.failed_calls) == 1
    assert paper_map_repository.failed_calls[0]["error_message"] == "PAPER_MAP_PROVIDER is not configured."


def test_paper_map_service_persists_failed_map_and_surfaces_provider_generation_errors() -> None:
    paper_map_repository = _FakePaperMapRepository()
    paper = _make_paper()
    service = _build_service(
        paper=paper,
        paper_map_repository=paper_map_repository,
        provider=_RaisingPaperMapProvider(
            PaperMapProviderError("Paper Map provider returned invalid JSON output.")
        ),
        responses_by_query={
            PaperMapService.RETRIEVAL_TASKS["overview"]: _retrieval_response(
                paper.id,
                PaperMapService.RETRIEVAL_TASKS["overview"],
                [_retrieved_chunk(paper_id=paper.id, chunk_index=0, text="retrieved evidence")],
            )
        },
    )

    with pytest.raises(PaperMapServiceError) as exc_info:
        service.generate(paper.id)

    assert exc_info.value.code == "paper_map_generation_failed"
    assert exc_info.value.status_code == 500
    assert len(paper_map_repository.failed_calls) == 1
    assert (
        paper_map_repository.failed_calls[0]["error_message"]
        == "Paper Map provider returned invalid JSON output."
    )


def test_paper_map_service_gets_persisted_map() -> None:
    paper = _make_paper()
    repo = _FakePaperMapRepository()
    now = datetime.now(timezone.utc)
    repo.record = SimpleNamespace(
        status="generated",
        map_json={
            "one_sentence_summary": _section_payload(
                "One-sentence summary",
                "Stored summary [1].",
                ["[1]"],
            ),
            "research_problem": _section_payload("Research problem", PAPER_MAP_INSUFFICIENT_TEXT, []),
            "contributions": _section_payload("Contributions", PAPER_MAP_INSUFFICIENT_TEXT, []),
            "method_pipeline": _section_payload("Method pipeline", PAPER_MAP_INSUFFICIENT_TEXT, []),
            "experiments": _section_payload("Experiments", PAPER_MAP_INSUFFICIENT_TEXT, []),
            "limitations": _section_payload("Limitations", PAPER_MAP_INSUFFICIENT_TEXT, []),
            "suggested_reading_path": _section_payload("Suggested reading path", PAPER_MAP_INSUFFICIENT_TEXT, []),
            "key_terms": [],
            "citations": [],
        },
        retrieval_trace_json=[],
        generated_at=now,
    )
    service = _build_service(paper=paper, paper_map_repository=repo)

    response = service.get_paper_map(paper.id)

    assert response.status == "generated"
    assert response.generated_at == now


def test_paper_map_service_rejects_missing_paper_for_get() -> None:
    service = _build_service(paper=None)
    service.paper_repository = _FakePaperRepository(None)

    with pytest.raises(PaperMapServiceError) as exc_info:
        service.get_paper_map(uuid4())

    assert exc_info.value.code == "paper_not_found"
    assert exc_info.value.status_code == 404


def test_paper_map_service_rejects_missing_paper_map_for_get() -> None:
    paper = _make_paper()
    service = _build_service(paper=paper)

    with pytest.raises(PaperMapServiceError) as exc_info:
        service.get_paper_map(paper.id)

    assert exc_info.value.code == "paper_map_not_found"
    assert exc_info.value.status_code == 404


def test_paper_map_service_rejects_invalid_persisted_retrieval_trace() -> None:
    paper = _make_paper()
    repo = _FakePaperMapRepository()
    repo.record = SimpleNamespace(
        status="generated",
        map_json={
            "one_sentence_summary": _section_payload(
                "One-sentence summary",
                "Stored summary [1].",
                ["[1]"],
            ),
            "research_problem": _section_payload("Research problem", PAPER_MAP_INSUFFICIENT_TEXT, []),
            "contributions": _section_payload("Contributions", PAPER_MAP_INSUFFICIENT_TEXT, []),
            "method_pipeline": _section_payload("Method pipeline", PAPER_MAP_INSUFFICIENT_TEXT, []),
            "experiments": _section_payload("Experiments", PAPER_MAP_INSUFFICIENT_TEXT, []),
            "limitations": _section_payload("Limitations", PAPER_MAP_INSUFFICIENT_TEXT, []),
            "suggested_reading_path": _section_payload("Suggested reading path", PAPER_MAP_INSUFFICIENT_TEXT, []),
            "key_terms": [],
            "citations": [],
        },
        retrieval_trace_json={"invalid": True},
        generated_at=datetime.now(timezone.utc),
    )
    service = _build_service(paper=paper, paper_map_repository=repo)

    with pytest.raises(PaperMapServiceError) as exc_info:
        service.get_paper_map(paper.id)

    assert exc_info.value.code == "paper_map_persistence_invalid"
    assert exc_info.value.status_code == 500
