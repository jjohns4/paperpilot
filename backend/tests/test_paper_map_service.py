"""Unit tests for bounded Paper Map service behavior."""

from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.core.config import Settings
from app.providers.paper_map_provider import (
    PaperMapProviderResult,
    PaperMapProviderConfigurationError,
    PaperMapProviderError,
    PaperMapProviderSection,
    PaperMapProviderSectionItem,
)
from app.rag.paper_map_prompting import PAPER_MAP_INSUFFICIENT_TEXT
from app.rag.paper_map_prompting import get_paper_map_section_specs
from app.schemas.paper import RetrievalResponse, RetrievedChunk
from app.services.paper_map_service import (
    LIMITATIONS_NO_DIRECT_EVIDENCE_TEXT,
    PaperMapService,
    PaperMapServiceError,
)

SECTION_SPECS = {spec.section_key: spec for spec in get_paper_map_section_specs()}


def _section_query(section_key: str, query_index: int = 0) -> str:
    return SECTION_SPECS[section_key].query_templates[query_index]


PaperMapService.RETRIEVAL_TASKS = {
    "overview": _section_query("one_sentence_summary"),
    "research_problem": _section_query("research_problem"),
    "contributions": _section_query("core_contributions"),
    "method_pipeline": _section_query("method_pipeline"),
    "experiments": _section_query("experiments_and_findings"),
    "limitations": _section_query("limitations"),
    "reading_path": _section_query("reading_suggestions"),
}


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
            provider=kwargs["provider"],
            model=kwargs["model"],
            error_message=None,
            generated_at=kwargs["generated_at"],
        )
        return self.record

    def upsert_failed(self, **kwargs):
        self.failed_calls.append(kwargs)
        self.record = SimpleNamespace(
            status="failed",
            map_json=kwargs["map_json"],
            retrieval_trace_json=kwargs["retrieval_trace_json"],
            provider=kwargs["provider"],
            model=kwargs["model"],
            error_message=kwargs["error_message"],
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
        "paper_map_model": "qwen-plus",
        "paper_map_retrieval_mode": "hybrid",
        "paper_map_top_k_per_query": 3,
        "paper_map_max_evidence_chunks": 12,
        "paper_map_max_context_chars": 12000,
        "paper_map_temperature": 0.0,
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
            "一句话总结",
            "基于证据的论文概述 [1]。",
            ["[1]"],
        ),
        research_problem=_provider_section(
            "研究问题",
            "论文试图解决一个研究问题 [2]。",
            ["[2]"],
        ),
        contributions=_provider_section(
            "核心贡献",
            "论文提出了一个有边界的阅读流程 [1]。",
            ["[1]"],
            items=[("贡献细节 [1]。", ["[1]"])],
        ),
        method_pipeline=_provider_section(
            "方法流程",
            "方法流程结合了检索与综合 [1]。",
            ["[1]"],
        ),
        experiments=_provider_section(
            "实验与结论",
            "实验结果评估了该方法 [2]。",
            ["[2]"],
        ),
        limitations=_provider_section(
            "局限性与不确定点",
            "局限性仍然受证据约束 [2]。",
            ["[2]"],
        ),
        suggested_reading_path=_provider_section(
            "阅读建议",
            "建议先读概述和方法部分 [1]。",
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
    assert response.provider == "mock"
    assert response.model == "mock-paper-map"
    assert provider.calls


def test_paper_map_service_calls_expected_fixed_retrieval_tasks() -> None:
    paper = _make_paper()
    service = _build_service(paper=paper)

    response = service.generate(paper.id)

    assert response.status == "failed"
    assert [call[1].query for call in service.retrieval_service.calls] == [
        query
        for spec in PaperMapService.SECTION_SPECS
        for query in spec.query_templates
    ]


def test_paper_map_service_deduplicates_evidence_chunks() -> None:
    paper = _make_paper()
    shared_chunk = _retrieved_chunk(paper_id=paper.id, chunk_index=0, text="shared evidence", rank=1)
    service = _build_service(
        paper=paper,
        responses_by_query={
            _section_query("one_sentence_summary"): _retrieval_response(
                paper.id,
                _section_query("one_sentence_summary"),
                [shared_chunk],
            ),
            _section_query("core_contributions"): _retrieval_response(
                paper.id,
                _section_query("core_contributions"),
                [shared_chunk],
            ),
        },
    )

    service.generate(paper.id)

    provider_call = service._provider.calls[0]
    section_bundles = provider_call["section_bundles"]
    assert sum(len(bundle.evidence_blocks) for bundle in section_bundles) == 2
    assert {
        block.citation_id
        for bundle in section_bundles
        for block in bundle.evidence_blocks
    } == {"[1]"}


def test_paper_map_service_keeps_sections_without_evidence_empty() -> None:
    paper = _make_paper()
    chunk = _retrieved_chunk(paper_id=paper.id, chunk_index=0, text="section evidence", rank=1)
    service = _build_service(
        paper=paper,
        responses_by_query={
            _section_query("one_sentence_summary"): _retrieval_response(
                paper.id,
                _section_query("one_sentence_summary"),
                [chunk],
            )
        },
    )

    service.generate(paper.id)

    provider_call = service._provider.calls[0]
    research_problem_bundle = next(
        bundle
        for bundle in provider_call["section_bundles"]
        if bundle.section_key == "research_problem"
    )
    assert research_problem_bundle.evidence_blocks == []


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
            _section_query("core_contributions"): _retrieval_response(
                paper.id,
                _section_query("core_contributions"),
                chunks,
            )
        },
    )

    service.generate(paper.id)

    provider_call = service._provider.calls[0]
    contribution_bundle = next(
        bundle
        for bundle in provider_call["section_bundles"]
        if bundle.section_key == "core_contributions"
    )
    assert len(contribution_bundle.evidence_blocks) == 2


def test_paper_map_service_respects_max_context_chars_without_mutating_original_chunks() -> None:
    paper = _make_paper()
    first_chunk = _retrieved_chunk(paper_id=paper.id, chunk_index=0, text="A" * 90, rank=1)
    second_chunk = _retrieved_chunk(paper_id=paper.id, chunk_index=1, text="B" * 90, rank=2)
    service = _build_service(
        paper=paper,
        settings=_make_settings(paper_map_max_context_chars=120),
        responses_by_query={
            _section_query("core_contributions"): _retrieval_response(
                paper.id,
                _section_query("core_contributions"),
                [first_chunk, second_chunk],
            )
        },
    )

    response = service.generate(paper.id)

    provider_call = service._provider.calls[0]
    contribution_bundle = next(
        bundle
        for bundle in provider_call["section_bundles"]
        if bundle.section_key == "core_contributions"
    )
    passed_blocks = contribution_bundle.evidence_blocks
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
                "一句话总结",
                "基于证据的论文概述 [1]。",
                ["[1]", "[999]"],
            ),
            research_problem=_provider_section("研究问题", PAPER_MAP_INSUFFICIENT_TEXT, []),
            contributions=_provider_section("核心贡献", PAPER_MAP_INSUFFICIENT_TEXT, []),
            method_pipeline=_provider_section("方法流程", PAPER_MAP_INSUFFICIENT_TEXT, []),
            experiments=_provider_section("实验与结论", PAPER_MAP_INSUFFICIENT_TEXT, []),
            limitations=_provider_section("局限性与不确定点", PAPER_MAP_INSUFFICIENT_TEXT, []),
            suggested_reading_path=_provider_section("阅读建议", PAPER_MAP_INSUFFICIENT_TEXT, []),
            key_terms=[PaperMapProviderSectionItem(text="retrieval", citation_ids=["[999]", "[1]"])],
        )
    )
    service = _build_service(
        paper=paper,
        provider=provider,
        responses_by_query={
            _section_query("one_sentence_summary"): _retrieval_response(
                paper.id,
                _section_query("one_sentence_summary"),
                [chunk],
            )
        },
    )

    response = service.generate(paper.id)

    assert response.one_sentence_summary.citation_ids == ["[1]"]
    assert response.key_terms[0].citation_ids == ["[1]"]
    assert [citation.citation_id for citation in response.citations] == ["[1]"]


def test_paper_map_service_repairs_invalid_inline_citation_markers_without_failing_section() -> None:
    paper = _make_paper()
    chunk = _retrieved_chunk(paper_id=paper.id, chunk_index=0, text="retrieved evidence", rank=1)
    provider = _FixedPaperMapProvider(
        PaperMapProviderResult(
            one_sentence_summary=_provider_section(
                "一句话总结",
                "基于证据的论文概述 [1]，以及伪造支持 [999]。",
                ["[1]"],
            ),
            research_problem=_provider_section("研究问题", PAPER_MAP_INSUFFICIENT_TEXT, []),
            contributions=_provider_section("核心贡献", PAPER_MAP_INSUFFICIENT_TEXT, []),
            method_pipeline=_provider_section("方法流程", PAPER_MAP_INSUFFICIENT_TEXT, []),
            experiments=_provider_section("实验与结论", PAPER_MAP_INSUFFICIENT_TEXT, []),
            limitations=_provider_section("局限性与不确定点", PAPER_MAP_INSUFFICIENT_TEXT, []),
            suggested_reading_path=_provider_section("阅读建议", PAPER_MAP_INSUFFICIENT_TEXT, []),
            key_terms=[],
        )
    )
    service = _build_service(
        paper=paper,
        provider=provider,
        responses_by_query={
            _section_query("one_sentence_summary"): _retrieval_response(
                paper.id,
                _section_query("one_sentence_summary"),
                [chunk],
            )
        },
    )

    response = service.generate(paper.id)

    assert response.status == "generated"
    assert response.one_sentence_summary.summary == "基于证据的论文概述 [1]，以及伪造支持 。"
    assert response.research_problem.summary == PAPER_MAP_INSUFFICIENT_TEXT
    assert "[999]" not in response.model_dump_json()


def test_paper_map_service_does_not_fail_whole_map_when_one_section_has_section_namespace_mismatch(
    caplog: pytest.LogCaptureFixture,
) -> None:
    paper = _make_paper()
    repo = _FakePaperMapRepository()
    overview_chunk = _retrieved_chunk(paper_id=paper.id, chunk_index=0, text="overview evidence", rank=1)
    problem_chunk = _retrieved_chunk(paper_id=paper.id, chunk_index=1, text="problem evidence", rank=1)
    provider = _FixedPaperMapProvider(
        PaperMapProviderResult(
            one_sentence_summary=_provider_section(
                "一句话总结",
                "可信总结 [1]。",
                ["citation_1"],
            ),
            research_problem=_provider_section(
                "研究问题",
                "研究问题看似有依据 [1]。",
                ["citation_1"],
            ),
            contributions=_provider_section("核心贡献", PAPER_MAP_INSUFFICIENT_TEXT, []),
            method_pipeline=_provider_section("方法流程", PAPER_MAP_INSUFFICIENT_TEXT, []),
            experiments=_provider_section("实验与结论", PAPER_MAP_INSUFFICIENT_TEXT, []),
            limitations=_provider_section("局限性与不确定点", PAPER_MAP_INSUFFICIENT_TEXT, []),
            suggested_reading_path=_provider_section("阅读建议", PAPER_MAP_INSUFFICIENT_TEXT, []),
            key_terms=[],
        )
    )
    service = _build_service(
        paper=paper,
        provider=provider,
        paper_map_repository=repo,
        responses_by_query={
            _section_query("one_sentence_summary"): _retrieval_response(
                paper.id,
                _section_query("one_sentence_summary"),
                [overview_chunk],
            ),
            _section_query("research_problem"): _retrieval_response(
                paper.id,
                _section_query("research_problem"),
                [problem_chunk],
            ),
        },
    )

    with caplog.at_level("WARNING"):
        response = service.generate(paper.id)

    assert response.status == "generated"
    assert repo.failed_calls == []
    assert response.one_sentence_summary.citation_ids == ["[1]"]
    assert response.one_sentence_summary.summary != PAPER_MAP_INSUFFICIENT_TEXT
    assert response.research_problem.summary == PAPER_MAP_INSUFFICIENT_TEXT
    assert response.research_problem.citation_ids == []
    assert "paper_id=" in caplog.text
    assert "section_key=research_problem" in caplog.text
    assert "allowed_citation_ids=['[2]']" in caplog.text
    assert "provider_returned_citation_ids=['citation_1']" in caplog.text
    assert "failed_citation_ids=['[1]']" in caplog.text
    assert "failure_reason=citations_outside_section_namespace" in caplog.text


def test_paper_map_service_repairs_common_provider_citation_formats() -> None:
    paper = _make_paper()
    chunk = _retrieved_chunk(paper_id=paper.id, chunk_index=0, text="retrieved evidence", rank=1)
    provider = _FixedPaperMapProvider(
        PaperMapProviderResult(
            one_sentence_summary=_provider_section(
                "一句话总结",
                "总结内容。",
                ["citation_1", "来源1", "1"],
                items=[("要点", ["citation_1"])],
            ),
            research_problem=_provider_section("研究问题", PAPER_MAP_INSUFFICIENT_TEXT, []),
            contributions=_provider_section("核心贡献", PAPER_MAP_INSUFFICIENT_TEXT, []),
            method_pipeline=_provider_section("方法流程", PAPER_MAP_INSUFFICIENT_TEXT, []),
            experiments=_provider_section("实验与结论", PAPER_MAP_INSUFFICIENT_TEXT, []),
            limitations=_provider_section("局限性与不确定点", PAPER_MAP_INSUFFICIENT_TEXT, []),
            suggested_reading_path=_provider_section("阅读建议", PAPER_MAP_INSUFFICIENT_TEXT, []),
            key_terms=[PaperMapProviderSectionItem(text="retrieval", citation_ids=["来源1"])],
        )
    )
    service = _build_service(
        paper=paper,
        provider=provider,
        responses_by_query={
            _section_query("one_sentence_summary"): _retrieval_response(
                paper.id,
                _section_query("one_sentence_summary"),
                [chunk],
            )
        },
    )

    response = service.generate(paper.id)

    assert response.status == "generated"
    assert response.one_sentence_summary.citation_ids == ["[1]"]
    assert response.one_sentence_summary.items[0].citation_ids == ["[1]"]
    assert response.key_terms[0].citation_ids == ["[1]"]


def test_paper_map_service_uses_section_aware_evidence_selection_and_direct_limitations_only() -> None:
    paper = _make_paper()
    provider = _FixedPaperMapProvider(
        PaperMapProviderResult(
            one_sentence_summary=_provider_section("一句话总结", "摘要总结。", ["[1]"]),
            research_problem=_provider_section("研究问题", "问题定义。", ["[2]"]),
            contributions=_provider_section("核心贡献", "核心贡献。", ["[1]"]),
            method_pipeline=_provider_section("方法流程", "方法流程。", ["[3]"]),
            experiments=_provider_section("实验与结论", "实验结果。", ["[4]"]),
            limitations=_provider_section("局限性与不确定点", PAPER_MAP_INSUFFICIENT_TEXT, []),
            suggested_reading_path=_provider_section("阅读建议", "先读摘要。", ["[1]"]),
            key_terms=[PaperMapProviderSectionItem(text="framework", citation_ids=["[3]"])],
        )
    )
    front_matter_chunk = _retrieved_chunk(
        paper_id=paper.id,
        chunk_index=0,
        section="Front Matter",
        text="Corresponding author. This work was supported by Grant 123456.",
        rank=1,
    )
    abstract_chunk = _retrieved_chunk(
        paper_id=paper.id,
        chunk_index=1,
        section="Abstract",
        text="Abstract—We propose a dynamic and static fusion framework for moving object detection.",
        rank=2,
    )
    introduction_chunk = _retrieved_chunk(
        paper_id=paper.id,
        chunk_index=2,
        section="Introduction",
        text="Moving object detection remains challenging because targets are small and dim.",
        rank=2,
    )
    method_chunk = _retrieved_chunk(
        paper_id=paper.id,
        chunk_index=3,
        section="Method",
        text="Our framework contains a static stream, a dynamic stream, and a fusion module.",
        rank=2,
    )
    experiment_chunk = _retrieved_chunk(
        paper_id=paper.id,
        chunk_index=4,
        section="Experiments",
        text="Experimental results report precision, recall, F1, and ablation gains over baselines.",
        rank=2,
    )
    service = _build_service(
        paper=paper,
        provider=provider,
        responses_by_query={
            _section_query("one_sentence_summary"): _retrieval_response(
                paper.id,
                _section_query("one_sentence_summary"),
                [front_matter_chunk, abstract_chunk],
            ),
            _section_query("research_problem"): _retrieval_response(
                paper.id,
                _section_query("research_problem"),
                [front_matter_chunk, introduction_chunk],
            ),
            _section_query("core_contributions"): _retrieval_response(
                paper.id,
                _section_query("core_contributions"),
                [front_matter_chunk, abstract_chunk],
            ),
            _section_query("method_pipeline"): _retrieval_response(
                paper.id,
                _section_query("method_pipeline"),
                [front_matter_chunk, method_chunk],
            ),
            _section_query("experiments_and_findings"): _retrieval_response(
                paper.id,
                _section_query("experiments_and_findings"),
                [method_chunk, experiment_chunk],
            ),
            _section_query("limitations"): _retrieval_response(
                paper.id,
                _section_query("limitations"),
                [introduction_chunk],
            ),
            _section_query("reading_suggestions"): _retrieval_response(
                paper.id,
                _section_query("reading_suggestions"),
                [abstract_chunk, method_chunk, experiment_chunk],
            ),
        },
    )

    response = service.generate(paper.id)

    assert response.status == "generated"
    provider_call = provider.calls[0]
    bundles = {bundle.section_key: bundle for bundle in provider_call["section_bundles"]}
    assert "Grant" not in bundles["research_problem"].evidence_blocks[0].text
    assert "Abstract" in bundles["one_sentence_summary"].evidence_blocks[0].text
    assert "challenging" in bundles["research_problem"].evidence_blocks[0].text
    assert "fusion module" in bundles["method_pipeline"].evidence_blocks[0].text
    assert "ablation gains" in bundles["experiments_and_findings"].evidence_blocks[0].text
    assert bundles["limitations"].evidence_blocks == []
    assert response.limitations.summary == LIMITATIONS_NO_DIRECT_EVIDENCE_TEXT
    assert response.limitations.citation_ids == []
    assert {citation.citation_id for citation in response.citations} == {"[1]", "[2]", "[3]", "[4]"}
    assert "embedding" not in response.model_dump_json()

    research_problem_trace = next(
        item
        for item in response.retrieval_trace
        if item.task_name == "research_problem" and item.chunk_index == front_matter_chunk.chunk_index
    )
    assert research_problem_trace.selected_for_map is False
    assert research_problem_trace.rejection_reason == "rejected_low_value_section"

    selected_experiment_trace = next(
        item
        for item in response.retrieval_trace
        if item.task_name == "experiments_and_findings"
        and item.chunk_index == experiment_chunk.chunk_index
    )
    assert selected_experiment_trace.selected_for_map is True
    assert selected_experiment_trace.selection_reason is not None
    assert "preferred_section:Experiments" in selected_experiment_trace.selection_reason


def test_paper_map_service_overwrites_old_failed_map_when_regenerated_successfully() -> None:
    paper = _make_paper()
    repo = _FakePaperMapRepository()
    repo.record = SimpleNamespace(
        status="failed",
        map_json={"failure_reason_code": "citation_validation_failed"},
        retrieval_trace_json=[],
        provider="mock",
        model="mock-paper-map",
        error_message="论文地图输出未通过证据校验。",
        generated_at=datetime.now(timezone.utc),
    )
    chunk = _retrieved_chunk(paper_id=paper.id, chunk_index=0, text="retrieved evidence", rank=1)
    service = _build_service(
        paper=paper,
        paper_map_repository=repo,
        responses_by_query={
            _section_query("one_sentence_summary"): _retrieval_response(
                paper.id,
                _section_query("one_sentence_summary"),
                [chunk],
            )
        },
    )

    response = service.generate(paper.id)

    assert response.status == "generated"
    assert repo.generated_calls
    assert repo.record.status == "generated"
    assert repo.record.error_message is None


def test_paper_map_service_does_not_expose_raw_embeddings() -> None:
    paper = _make_paper()
    chunk = _retrieved_chunk(paper_id=paper.id, chunk_index=0, text="retrieved evidence", rank=1)
    service = _build_service(
        paper=paper,
        responses_by_query={
            _section_query("one_sentence_summary"): _retrieval_response(
                paper.id,
                _section_query("one_sentence_summary"),
                [chunk],
            )
        },
    )

    response = service.generate(paper.id)
    dumped = response.model_dump()

    assert "embedding" not in dumped
    assert "embedding" not in response.model_dump_json()


def test_paper_map_service_persists_section_key_in_retrieval_trace_json() -> None:
    paper = _make_paper()
    repo = _FakePaperMapRepository()
    chunk = _retrieved_chunk(paper_id=paper.id, chunk_index=0, text="retrieved evidence", rank=1)
    service = _build_service(
        paper=paper,
        paper_map_repository=repo,
        responses_by_query={
            _section_query("one_sentence_summary"): _retrieval_response(
                paper.id,
                _section_query("one_sentence_summary"),
                [chunk],
            )
        },
    )

    service.generate(paper.id)

    assert repo.generated_calls
    assert repo.generated_calls[0]["retrieval_trace_json"][0]["section_key"] == "one_sentence_summary"
    assert repo.generated_calls[0]["retrieval_trace_json"][0]["task_name"] == "one_sentence_summary"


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
    assert response.provider == "mock"
    assert response.failure_reason_code == "retrieval_no_evidence"
    assert response.one_sentence_summary.title == "一句话总结"
    assert response.one_sentence_summary.summary == PAPER_MAP_INSUFFICIENT_TEXT
    assert response.citations == []
    assert len(paper_map_repository.failed_calls) == 1
    assert (
        paper_map_repository.failed_calls[0]["error_message"]
        == "未找到可用于生成论文地图的证据片段。"
    )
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
            _section_query("one_sentence_summary"): _retrieval_response(
                paper.id,
                _section_query("one_sentence_summary"),
                [_retrieved_chunk(paper_id=paper.id, chunk_index=0, text="retrieved evidence")],
            )
        },
    )

    with pytest.raises(PaperMapServiceError) as exc_info:
        service.generate(paper.id)

    assert exc_info.value.code == "provider_unavailable"
    assert exc_info.value.status_code == 503
    assert len(paper_map_repository.failed_calls) == 1
    assert paper_map_repository.failed_calls[0]["error_message"] == "PAPER_MAP_PROVIDER is not configured."
    assert (
        paper_map_repository.failed_calls[0]["map_json"]["failure_reason_code"]
        == "provider_unavailable"
    )


def test_paper_map_service_defers_missing_dashscope_key_failure_until_provider_use() -> None:
    paper = _make_paper()
    service = PaperMapService(
        session=SimpleNamespace(),
        settings=Settings(
            _env_file=None,
            paper_map_provider="dashscope",
            dashscope_api_key=None,
        ),
        retrieval_service=_FakeRetrievalService(
            {
                _section_query("one_sentence_summary"): _retrieval_response(
                    paper.id,
                    _section_query("one_sentence_summary"),
                    [_retrieved_chunk(paper_id=paper.id, chunk_index=0, text="retrieved evidence")],
                )
            }
        ),
        paper_repository=_FakePaperRepository(paper),
        paper_map_repository=_FakePaperMapRepository(),
    )

    with pytest.raises(PaperMapServiceError) as exc_info:
        service.generate(paper.id)

    assert exc_info.value.code == "provider_unavailable"
    assert (
        str(exc_info.value)
        == "DASHSCOPE_API_KEY is required when PAPER_MAP_PROVIDER=dashscope."
    )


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
            _section_query("one_sentence_summary"): _retrieval_response(
                paper.id,
                _section_query("one_sentence_summary"),
                [_retrieved_chunk(paper_id=paper.id, chunk_index=0, text="retrieved evidence")],
            )
        },
    )

    with pytest.raises(PaperMapServiceError) as exc_info:
        service.generate(paper.id)

    assert exc_info.value.code == "provider_format_failed"
    assert exc_info.value.status_code == 500
    assert len(paper_map_repository.failed_calls) == 1
    assert (
        paper_map_repository.failed_calls[0]["error_message"]
        == "Paper Map provider returned invalid JSON output."
    )
    assert (
        paper_map_repository.failed_calls[0]["map_json"]["failure_reason_code"]
        == "provider_format_failed"
    )


def test_paper_map_service_gets_persisted_map() -> None:
    paper = _make_paper()
    repo = _FakePaperMapRepository()
    now = datetime.now(timezone.utc)
    repo.record = SimpleNamespace(
        status="generated",
        map_json={
            "one_sentence_summary": _section_payload(
                "一句话总结",
                "已存储总结 [1]。",
                ["[1]"],
            ),
            "research_problem": _section_payload("研究问题", PAPER_MAP_INSUFFICIENT_TEXT, []),
            "contributions": _section_payload("核心贡献", PAPER_MAP_INSUFFICIENT_TEXT, []),
            "method_pipeline": _section_payload("方法流程", PAPER_MAP_INSUFFICIENT_TEXT, []),
            "experiments": _section_payload("实验与结论", PAPER_MAP_INSUFFICIENT_TEXT, []),
            "limitations": _section_payload("局限性与不确定点", PAPER_MAP_INSUFFICIENT_TEXT, []),
            "suggested_reading_path": _section_payload("阅读建议", PAPER_MAP_INSUFFICIENT_TEXT, []),
            "key_terms": [],
            "citations": [],
        },
        retrieval_trace_json=[],
        provider="dashscope",
        model="qwen-plus",
        error_message=None,
        generated_at=now,
    )
    service = _build_service(paper=paper, paper_map_repository=repo)

    response = service.get_paper_map(paper.id)

    assert response.status == "generated"
    assert response.provider == "dashscope"
    assert response.model == "qwen-plus"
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
                "一句话总结",
                "已存储总结 [1]。",
                ["[1]"],
            ),
            "research_problem": _section_payload("研究问题", PAPER_MAP_INSUFFICIENT_TEXT, []),
            "contributions": _section_payload("核心贡献", PAPER_MAP_INSUFFICIENT_TEXT, []),
            "method_pipeline": _section_payload("方法流程", PAPER_MAP_INSUFFICIENT_TEXT, []),
            "experiments": _section_payload("实验与结论", PAPER_MAP_INSUFFICIENT_TEXT, []),
            "limitations": _section_payload("局限性与不确定点", PAPER_MAP_INSUFFICIENT_TEXT, []),
            "suggested_reading_path": _section_payload("阅读建议", PAPER_MAP_INSUFFICIENT_TEXT, []),
            "key_terms": [],
            "citations": [],
        },
        retrieval_trace_json={"invalid": True},
        provider="dashscope",
        model="qwen-plus",
        error_message=None,
        generated_at=datetime.now(timezone.utc),
    )
    service = _build_service(paper=paper, paper_map_repository=repo)

    with pytest.raises(PaperMapServiceError) as exc_info:
        service.get_paper_map(paper.id)

    assert exc_info.value.code == "paper_map_persistence_invalid"
    assert exc_info.value.status_code == 500
