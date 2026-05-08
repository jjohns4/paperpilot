"""Unit tests for grounded QA providers."""

import sys
from types import ModuleType, SimpleNamespace

from pydantic import SecretStr

from app.providers.qa_provider import (
    MockQAProvider,
    OpenAIQAProvider,
    QAEvidenceBlock,
    QAProviderConfigurationError,
)
from app.rag.qa_prompting import UNSUPPORTED_ANSWER_TEXT, build_qa_messages


def test_mock_qa_provider_is_deterministic() -> None:
    provider = MockQAProvider()
    evidence = [
        QAEvidenceBlock(
            citation_id="[1]",
            chunk_id="chunk-1",
            chunk_index=0,
            page_start=1,
            page_end=1,
            section="Method",
            text="The method uses retrieval grounding for paper answers.",
        )
    ]

    first = provider.generate_answer("What method is used?", evidence)
    second = provider.generate_answer("What method is used?", evidence)

    assert first == second
    assert first.unsupported is False
    assert first.answer.startswith("根据论文证据，")
    assert first.cited_citation_ids == ["[1]"]


def test_openai_qa_provider_requires_api_key() -> None:
    try:
        OpenAIQAProvider(
            api_key=SecretStr(""),
            model_name="gpt-5.4-mini",
            temperature=0.0,
            reasoning_effort="low",
        )
    except QAProviderConfigurationError as exc:
        assert "OPENAI_API_KEY" in str(exc)
    else:
        raise AssertionError("Expected missing API key to raise configuration error.")


def test_mock_qa_provider_returns_unsupported_without_matching_evidence() -> None:
    provider = MockQAProvider()
    evidence = [
        QAEvidenceBlock(
            citation_id="[1]",
            chunk_id="chunk-1",
            chunk_index=0,
            page_start=1,
            page_end=1,
            section="Results",
            text="This section reports evaluation numbers only.",
        )
    ]

    result = provider.generate_answer("What optimizer is used?", evidence)

    assert result.unsupported is True
    assert result.answer == UNSUPPORTED_ANSWER_TEXT
    assert result.cited_citation_ids == []


def test_build_qa_messages_require_chinese_grounded_answers() -> None:
    system_prompt, user_prompt = build_qa_messages(
        "这篇论文的方法是什么？",
        [
            QAEvidenceBlock(
                citation_id="[1]",
                chunk_id="chunk-1",
                chunk_index=0,
                page_start=1,
                page_end=1,
                section="Method",
                text="The method uses grounded retrieval.",
            )
        ],
    )

    assert "简洁中文" in system_prompt
    assert UNSUPPORTED_ANSWER_TEXT in system_prompt
    assert "问题：" in user_prompt
    assert "证据片段" in user_prompt


def test_openai_qa_provider_uses_strict_structured_output(monkeypatch) -> None:
    captured_calls: list[dict] = []

    class FakeResponses:
        def create(self, **kwargs):
            captured_calls.append(kwargs)
            return SimpleNamespace(
                output_text='{"answer":"Grounded answer [1]","unsupported":false,"citations":["[1]"]}'
            )

    class FakeOpenAI:
        def __init__(self, *, api_key: str) -> None:
            self.api_key = api_key
            self.responses = FakeResponses()

    fake_module = ModuleType("openai")
    fake_module.OpenAI = FakeOpenAI
    monkeypatch.setitem(sys.modules, "openai", fake_module)

    provider = OpenAIQAProvider(
        api_key=SecretStr("test-key"),
        model_name="gpt-5.4-mini",
        temperature=0.0,
        reasoning_effort="low",
    )

    result = provider.generate_answer(
        "What method is used?",
        [
            QAEvidenceBlock(
                citation_id="[1]",
                chunk_id="chunk-1",
                chunk_index=0,
                page_start=1,
                page_end=1,
                section="Method",
                text="The method uses grounded retrieval.",
            )
        ],
    )

    assert result.cited_citation_ids == ["[1]"]
    assert captured_calls
    assert captured_calls[0]["text"]["format"]["strict"] is True
