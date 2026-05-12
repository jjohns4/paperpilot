"""Unit tests for bounded Paper Map providers."""

import sys
from types import ModuleType, SimpleNamespace

from pydantic import SecretStr

from app.providers.paper_map_provider import (
    DashScopePaperMapProvider,
    MockPaperMapProvider,
    PaperMapEvidenceBlock,
    PaperMapProviderConfigurationError,
)
from app.rag.paper_map_prompting import (
    PAPER_MAP_INSUFFICIENT_TEXT,
    PaperMapSectionEvidenceBundle,
    get_paper_map_section_specs,
    build_paper_map_messages,
)
from app.schemas.paper_map import PaperMapResponse

SECTION_SPECS = {spec.section_key: spec for spec in get_paper_map_section_specs()}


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


def _section_bundle(
    section_key: str,
    evidence_blocks: list[PaperMapEvidenceBlock],
) -> PaperMapSectionEvidenceBundle:
    spec = SECTION_SPECS[section_key]
    return PaperMapSectionEvidenceBundle(
        section_key=spec.section_key,
        response_key=spec.response_key,
        section_title=spec.section_title,
        question=spec.question,
        query_family=spec.query_templates,
        evidence_blocks=evidence_blocks,
        recommended_evidence_count=spec.recommended_evidence_count,
        allow_insufficient=spec.allow_insufficient,
    )


def test_mock_paper_map_provider_is_deterministic() -> None:
    provider = MockPaperMapProvider()
    evidence = [
        _evidence_block("[1]", "The paper proposes retrieval-grounded reading workflows."),
        _evidence_block("[2]", "Experiments evaluate grounded retrieval and question answering."),
    ]

    first = provider.generate_map(
        paper_id="paper-1",
        section_bundles=[
            _section_bundle("one_sentence_summary", evidence[:1]),
            _section_bundle("research_problem", evidence[:1]),
            _section_bundle("core_contributions", evidence[:1]),
            _section_bundle("method_pipeline", evidence[:1]),
            _section_bundle("experiments_and_findings", evidence[1:]),
            _section_bundle("limitations", evidence[1:]),
            _section_bundle("reading_suggestions", evidence[:1]),
        ],
    )
    second = provider.generate_map(
        paper_id="paper-1",
        section_bundles=[
            _section_bundle("one_sentence_summary", evidence[:1]),
            _section_bundle("research_problem", evidence[:1]),
            _section_bundle("core_contributions", evidence[:1]),
            _section_bundle("method_pipeline", evidence[:1]),
            _section_bundle("experiments_and_findings", evidence[1:]),
            _section_bundle("limitations", evidence[1:]),
            _section_bundle("reading_suggestions", evidence[:1]),
        ],
    )

    assert first == second
    assert first.one_sentence_summary.citation_ids == ["[1]"]
    assert "这篇论文可以先这样理解" in first.one_sentence_summary.summary


def test_dashscope_paper_map_provider_requires_api_key() -> None:
    try:
        DashScopePaperMapProvider(
            api_key=SecretStr(""),
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
            model_name="qwen-plus",
            temperature=0.0,
        )
    except PaperMapProviderConfigurationError as exc:
        assert (
            str(exc)
            == "DASHSCOPE_API_KEY is required when PAPER_MAP_PROVIDER=dashscope."
        )
    else:
        raise AssertionError("Expected missing API key to raise configuration error.")


def test_mock_paper_map_provider_returns_insufficient_sections_without_trace_support() -> None:
    provider = MockPaperMapProvider()
    result = provider.generate_map(
        paper_id="paper-1",
        section_bundles=[
            _section_bundle(
                "one_sentence_summary",
                [_evidence_block("[1]", "Only one method paragraph is available.")],
            ),
            _section_bundle("research_problem", []),
            _section_bundle("core_contributions", []),
            _section_bundle("method_pipeline", []),
            _section_bundle("experiments_and_findings", []),
            _section_bundle("limitations", []),
            _section_bundle("reading_suggestions", []),
        ],
    )

    assert result.research_problem.summary == PAPER_MAP_INSUFFICIENT_TEXT


def test_mock_paper_map_provider_output_can_be_converted_to_response_schema() -> None:
    provider = MockPaperMapProvider()
    result = provider.generate_map(
        paper_id="paper-1",
        section_bundles=[
            _section_bundle(
                "one_sentence_summary",
                [_evidence_block("[1]", "The paper proposes retrieval-grounded reading workflows.")],
            ),
            _section_bundle("research_problem", []),
            _section_bundle("core_contributions", []),
            _section_bundle("method_pipeline", []),
            _section_bundle("experiments_and_findings", []),
            _section_bundle("limitations", []),
            _section_bundle("reading_suggestions", []),
        ],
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


def test_dashscope_paper_map_provider_uses_chat_completions_json_output(monkeypatch) -> None:
    captured_calls: list[dict] = []
    captured_client_kwargs: list[dict] = []

    class FakeChatCompletions:
        def create(self, **kwargs):
            captured_calls.append(kwargs)
            return SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        message=SimpleNamespace(
                            content=(
                                '{"one_sentence_summary":{"title":"一句话总结","summary":"中文总结 [1]",'
                                '"items":[],"citation_ids":["[1]"]},'
                                '"research_problem":{"title":"研究问题","summary":"研究问题 [1]","items":[],"citation_ids":["[1]"]},'
                                '"contributions":{"title":"核心贡献","summary":"核心贡献 [1]","items":[],"citation_ids":["[1]"]},'
                                '"method_pipeline":{"title":"方法流程","summary":"方法流程 [1]","items":[],"citation_ids":["[1]"]},'
                                '"experiments":{"title":"实验与结论","summary":"实验与结论 [1]","items":[],"citation_ids":["[1]"]},'
                                '"limitations":{"title":"局限性与不确定点","summary":"局限性 [1]","items":[],"citation_ids":["[1]"]},'
                                '"suggested_reading_path":{"title":"阅读建议","summary":"阅读建议 [1]","items":[],"citation_ids":["[1]"]},'
                                '"key_terms":[{"text":"retrieval","citation_ids":["[1]"]}]}'
                            )
                        )
                    )
                ]
            )

    class FakeOpenAI:
        def __init__(self, **kwargs) -> None:
            captured_client_kwargs.append(kwargs)
            self.chat = SimpleNamespace(completions=FakeChatCompletions())

    fake_module = ModuleType("openai")
    fake_module.OpenAI = FakeOpenAI
    monkeypatch.setitem(sys.modules, "openai", fake_module)

    provider = DashScopePaperMapProvider(
        api_key=SecretStr("test-key"),
        base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        model_name="qwen-plus",
        temperature=0.0,
    )

    result = provider.generate_map(
        paper_id="paper-1",
        section_bundles=[
            _section_bundle(
                "one_sentence_summary",
                [_evidence_block("[1]", "The paper proposes retrieval-grounded reading workflows.")],
            ),
            _section_bundle("research_problem", []),
            _section_bundle("core_contributions", []),
            _section_bundle("method_pipeline", []),
            _section_bundle("experiments_and_findings", []),
            _section_bundle("limitations", []),
            _section_bundle("reading_suggestions", []),
        ],
    )

    assert result.one_sentence_summary.citation_ids == ["[1]"]
    assert captured_client_kwargs == [
        {
            "api_key": "test-key",
            "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        }
    ]
    assert captured_calls
    assert captured_calls[0]["response_format"] == {"type": "json_object"}
    assert captured_calls[0]["model"] == "qwen-plus"
    assert "分区证据" in captured_calls[0]["messages"][1]["content"]
    assert "每个 section 只能使用该 section 下提供的证据编号" in captured_calls[0]["messages"][0]["content"]


def test_build_paper_map_messages_require_chinese_reading_guide() -> None:
    system_prompt, user_prompt = build_paper_map_messages(
        paper_id="paper-1",
        section_bundles=[
            _section_bundle(
                "one_sentence_summary",
                [_evidence_block("[1]", "The paper proposes retrieval-grounded reading workflows.")],
            ),
            _section_bundle("research_problem", []),
            _section_bundle("core_contributions", []),
            _section_bundle("method_pipeline", []),
            _section_bundle("experiments_and_findings", []),
            _section_bundle("limitations", []),
            _section_bundle("reading_suggestions", []),
        ],
    )

    assert "分区证据" in system_prompt
    assert "每个 section 只能使用该 section 下提供的证据编号" in system_prompt
    assert PAPER_MAP_INSUFFICIENT_TEXT in system_prompt
    assert "core_contributions -> contributions" in user_prompt
    assert "阅读任务" in user_prompt
    assert "关键术语" in user_prompt
