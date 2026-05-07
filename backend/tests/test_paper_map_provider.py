"""Unit tests for bounded Paper Map providers."""

import sys
from types import ModuleType, SimpleNamespace

from pydantic import SecretStr

from app.providers.paper_map_provider import (
    MockPaperMapProvider,
    OpenAIPaperMapProvider,
    PaperMapEvidenceBlock,
    PaperMapProviderConfigurationError,
    PaperMapTraceInput,
)
from app.rag.paper_map_prompting import PAPER_MAP_INSUFFICIENT_TEXT
from app.schemas.paper_map import PaperMapResponse


def _evidence_block(citation_id: str, text: str) -> PaperMapEvidenceBlock:
    return PaperMapEvidenceBlock(
        citation_id=citation_id,
        chunk_id=f"chunk-{citation_id}",
        chunk_index=int(citation_id.strip("[]")),
        page_start=1,
        page_end=1,
        section="Method",
        text=text,
    )


def _trace_item(task_name: str, citation_id: str) -> PaperMapTraceInput:
    return PaperMapTraceInput(
        task_name=task_name,
        query=f"query for {task_name}",
        chunk_id=f"chunk-{citation_id}",
        chunk_index=int(citation_id.strip("[]")),
        page_start=1,
        page_end=1,
        section="Method",
        rank=1,
        selected_for_map=True,
        citation_id=citation_id,
        final_score=0.9,
        vector_score=0.7,
        lexical_score=0.3,
    )


def test_mock_paper_map_provider_is_deterministic() -> None:
    provider = MockPaperMapProvider()
    evidence = [
        _evidence_block("[1]", "The paper proposes retrieval-grounded reading workflows."),
        _evidence_block("[2]", "Experiments evaluate grounded retrieval and question answering."),
    ]
    trace = [
        _trace_item("overview", "[1]"),
        _trace_item("experiments", "[2]"),
    ]
    section_titles = {
        "one_sentence_summary": "One-sentence summary",
        "research_problem": "Research problem",
        "contributions": "Contributions",
        "method_pipeline": "Method pipeline",
        "experiments": "Experiments",
        "limitations": "Limitations",
        "suggested_reading_path": "Suggested reading path",
    }

    first = provider.generate_map(
        paper_id="paper-1",
        evidence_blocks=evidence,
        retrieval_trace=trace,
        section_titles=section_titles,
    )
    second = provider.generate_map(
        paper_id="paper-1",
        evidence_blocks=evidence,
        retrieval_trace=trace,
        section_titles=section_titles,
    )

    assert first == second
    assert first.one_sentence_summary.citation_ids == ["[1]"]


def test_openai_paper_map_provider_requires_api_key() -> None:
    try:
        OpenAIPaperMapProvider(
            api_key=SecretStr(""),
            model_name="gpt-5.4-mini",
            temperature=0.0,
            reasoning_effort="medium",
        )
    except PaperMapProviderConfigurationError as exc:
        assert "OPENAI_API_KEY" in str(exc)
    else:
        raise AssertionError("Expected missing API key to raise configuration error.")


def test_mock_paper_map_provider_returns_insufficient_sections_without_trace_support() -> None:
    provider = MockPaperMapProvider()
    result = provider.generate_map(
        paper_id="paper-1",
        evidence_blocks=[_evidence_block("[1]", "Only one method paragraph is available.")],
        retrieval_trace=[],
        section_titles={
            "one_sentence_summary": "One-sentence summary",
            "research_problem": "Research problem",
            "contributions": "Contributions",
            "method_pipeline": "Method pipeline",
            "experiments": "Experiments",
            "limitations": "Limitations",
            "suggested_reading_path": "Suggested reading path",
        },
    )

    assert result.research_problem.summary == PAPER_MAP_INSUFFICIENT_TEXT


def test_mock_paper_map_provider_output_can_be_converted_to_response_schema() -> None:
    provider = MockPaperMapProvider()
    result = provider.generate_map(
        paper_id="paper-1",
        evidence_blocks=[_evidence_block("[1]", "The paper proposes retrieval-grounded reading workflows.")],
        retrieval_trace=[_trace_item("overview", "[1]")],
        section_titles={
            "one_sentence_summary": "One-sentence summary",
            "research_problem": "Research problem",
            "contributions": "Contributions",
            "method_pipeline": "Method pipeline",
            "experiments": "Experiments",
            "limitations": "Limitations",
            "suggested_reading_path": "Suggested reading path",
        },
    )

    response = PaperMapResponse.model_validate(
        {
            "paper_id": "48b0dcf9-b304-45c4-8fb5-36ebdfe30a44",
            "status": "generated",
            "one_sentence_summary": {
                "title": result.one_sentence_summary.title,
                "summary": result.one_sentence_summary.summary,
                "items": [
                    {"text": item.text, "citation_ids": item.citation_ids}
                    for item in result.one_sentence_summary.items
                ],
                "citation_ids": result.one_sentence_summary.citation_ids,
            },
            "research_problem": {
                "title": result.research_problem.title,
                "summary": result.research_problem.summary,
                "items": [],
                "citation_ids": result.research_problem.citation_ids,
            },
            "contributions": {
                "title": result.contributions.title,
                "summary": result.contributions.summary,
                "items": [],
                "citation_ids": result.contributions.citation_ids,
            },
            "method_pipeline": {
                "title": result.method_pipeline.title,
                "summary": result.method_pipeline.summary,
                "items": [],
                "citation_ids": result.method_pipeline.citation_ids,
            },
            "experiments": {
                "title": result.experiments.title,
                "summary": result.experiments.summary,
                "items": [],
                "citation_ids": result.experiments.citation_ids,
            },
            "limitations": {
                "title": result.limitations.title,
                "summary": result.limitations.summary,
                "items": [],
                "citation_ids": result.limitations.citation_ids,
            },
            "suggested_reading_path": {
                "title": result.suggested_reading_path.title,
                "summary": result.suggested_reading_path.summary,
                "items": [],
                "citation_ids": result.suggested_reading_path.citation_ids,
            },
            "key_terms": [
                {"text": item.text, "citation_ids": item.citation_ids}
                for item in result.key_terms
            ],
            "citations": [],
            "retrieval_trace": [],
            "generated_at": None,
        }
    )

    assert response.status == "generated"


def test_openai_paper_map_provider_uses_strict_structured_output(monkeypatch) -> None:
    captured_calls: list[dict] = []

    class FakeResponses:
        def create(self, **kwargs):
            captured_calls.append(kwargs)
            return SimpleNamespace(
                output_text=(
                    '{"one_sentence_summary":{"title":"One-sentence summary","summary":"Summary [1]",'
                    '"items":[],"citation_ids":["[1]"]},'
                    '"research_problem":{"title":"Research problem","summary":"Problem [1]","items":[],"citation_ids":["[1]"]},'
                    '"contributions":{"title":"Contributions","summary":"Contrib [1]","items":[],"citation_ids":["[1]"]},'
                    '"method_pipeline":{"title":"Method pipeline","summary":"Method [1]","items":[],"citation_ids":["[1]"]},'
                    '"experiments":{"title":"Experiments","summary":"Experiments [1]","items":[],"citation_ids":["[1]"]},'
                    '"limitations":{"title":"Limitations","summary":"Limits [1]","items":[],"citation_ids":["[1]"]},'
                    '"suggested_reading_path":{"title":"Suggested reading path","summary":"Read [1]","items":[],"citation_ids":["[1]"]},'
                    '"key_terms":[{"text":"retrieval","citation_ids":["[1]"]}]}'
                )
            )

    class FakeOpenAI:
        def __init__(self, *, api_key: str) -> None:
            self.api_key = api_key
            self.responses = FakeResponses()

    fake_module = ModuleType("openai")
    fake_module.OpenAI = FakeOpenAI
    monkeypatch.setitem(sys.modules, "openai", fake_module)

    provider = OpenAIPaperMapProvider(
        api_key=SecretStr("test-key"),
        model_name="gpt-5.4-mini",
        temperature=0.0,
        reasoning_effort="medium",
    )

    result = provider.generate_map(
        paper_id="paper-1",
        evidence_blocks=[_evidence_block("[1]", "The paper proposes retrieval-grounded reading workflows.")],
        retrieval_trace=[_trace_item("overview", "[1]")],
        section_titles={
            "one_sentence_summary": "One-sentence summary",
            "research_problem": "Research problem",
            "contributions": "Contributions",
            "method_pipeline": "Method pipeline",
            "experiments": "Experiments",
            "limitations": "Limitations",
            "suggested_reading_path": "Suggested reading path",
        },
    )

    assert result.one_sentence_summary.citation_ids == ["[1]"]
    assert captured_calls
    assert captured_calls[0]["text"]["format"]["strict"] is True
