"""Unit tests for grounded QA providers."""

import sys
from types import ModuleType, SimpleNamespace

import pytest
from pydantic import SecretStr

from app.core.outbound_proxy import OUTBOUND_PROXY_PRODUCT_ERROR_MESSAGE
from app.providers.qa_provider import (
    DashScopeQAProvider,
    MockQAProvider,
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


def test_dashscope_qa_provider_requires_api_key() -> None:
    try:
        DashScopeQAProvider(
            api_key=SecretStr(""),
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
            model_name="qwen-plus",
            temperature=0.0,
        )
    except QAProviderConfigurationError as exc:
        assert str(exc) == "DASHSCOPE_API_KEY is required when QA_PROVIDER=dashscope."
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
    assert "[1]" in system_prompt
    assert "紧跟对应证据编号" in system_prompt
    assert UNSUPPORTED_ANSWER_TEXT in system_prompt
    assert "citation_ids" in user_prompt
    assert "问题：" in user_prompt
    assert "证据片段" in user_prompt


def test_dashscope_qa_provider_uses_chat_completions_json_output(monkeypatch) -> None:
    captured_calls: list[dict] = []
    captured_client_kwargs: list[dict] = []

    class FakeChatCompletions:
        def create(self, **kwargs):
            captured_calls.append(kwargs)
            return SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        message=SimpleNamespace(
                            content='{"answer":"Grounded answer [1]","unsupported":false,"citations":["[1]"]}'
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

    provider = DashScopeQAProvider(
        api_key=SecretStr("test-key"),
        base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        model_name="qwen-plus",
        temperature=0.0,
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
    assert captured_client_kwargs[0]["api_key"] == "test-key"
    assert (
        captured_client_kwargs[0]["base_url"]
        == "https://dashscope.aliyuncs.com/compatible-mode/v1"
    )
    assert "http_client" in captured_client_kwargs[0]
    assert captured_calls
    assert captured_calls[0]["response_format"] == {"type": "json_object"}
    assert captured_calls[0]["model"] == "qwen-plus"


def test_dashscope_qa_provider_accepts_inline_answer_citations(monkeypatch) -> None:
    class FakeChatCompletions:
        def create(self, **kwargs):
            del kwargs
            return SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        message=SimpleNamespace(
                            content='{"answer":"方法使用了 grounded retrieval [1]","unsupported":false}'
                        )
                    )
                ]
            )

    class FakeOpenAI:
        def __init__(self, **kwargs) -> None:
            del kwargs
            self.chat = SimpleNamespace(completions=FakeChatCompletions())

    fake_module = ModuleType("openai")
    fake_module.OpenAI = FakeOpenAI
    monkeypatch.setitem(sys.modules, "openai", fake_module)

    provider = DashScopeQAProvider(
        api_key=SecretStr("test-key"),
        base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        model_name="qwen-plus",
        temperature=0.0,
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

    assert result.answer.endswith("[1]")
    assert result.cited_citation_ids == ["[1]"]


def test_dashscope_qa_provider_normalizes_numeric_citation_ids(monkeypatch) -> None:
    class FakeChatCompletions:
        def create(self, **kwargs):
            del kwargs
            return SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        message=SimpleNamespace(
                            content='{"answer":"结论见 [1][2]","unsupported":false,"citation_ids":[1,2]}'
                        )
                    )
                ]
            )

    class FakeOpenAI:
        def __init__(self, **kwargs) -> None:
            del kwargs
            self.chat = SimpleNamespace(completions=FakeChatCompletions())

    fake_module = ModuleType("openai")
    fake_module.OpenAI = FakeOpenAI
    monkeypatch.setitem(sys.modules, "openai", fake_module)

    provider = DashScopeQAProvider(
        api_key=SecretStr("test-key"),
        base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        model_name="qwen-plus",
        temperature=0.0,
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
            ),
            QAEvidenceBlock(
                citation_id="[2]",
                chunk_id="chunk-2",
                chunk_index=1,
                page_start=2,
                page_end=2,
                section="Results",
                text="The experiments validate the method.",
            ),
        ],
    )

    assert result.cited_citation_ids == ["[1]", "[2]"]


def test_dashscope_qa_provider_normalizes_string_citations(monkeypatch) -> None:
    class FakeChatCompletions:
        def create(self, **kwargs):
            del kwargs
            return SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        message=SimpleNamespace(
                            content='{"answer":"结论见 [1][2]","unsupported":false,"citations":["1","2"]}'
                        )
                    )
                ]
            )

    class FakeOpenAI:
        def __init__(self, **kwargs) -> None:
            del kwargs
            self.chat = SimpleNamespace(completions=FakeChatCompletions())

    fake_module = ModuleType("openai")
    fake_module.OpenAI = FakeOpenAI
    monkeypatch.setitem(sys.modules, "openai", fake_module)

    provider = DashScopeQAProvider(
        api_key=SecretStr("test-key"),
        base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        model_name="qwen-plus",
        temperature=0.0,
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
            ),
            QAEvidenceBlock(
                citation_id="[2]",
                chunk_id="chunk-2",
                chunk_index=1,
                page_start=2,
                page_end=2,
                section="Results",
                text="The experiments validate the method.",
            ),
        ],
    )

    assert result.cited_citation_ids == ["[1]", "[2]"]


def test_dashscope_qa_provider_maps_proxy_configuration_error(monkeypatch) -> None:
    class FakeChatCompletions:
        def create(self, **kwargs):
            del kwargs
            raise RuntimeError("Unknown scheme for proxy URL URL('socks://127.0.0.1:7897/')")

    class FakeOpenAI:
        def __init__(self, **kwargs) -> None:
            del kwargs
            self.chat = SimpleNamespace(completions=FakeChatCompletions())

    fake_module = ModuleType("openai")
    fake_module.OpenAI = FakeOpenAI
    monkeypatch.setitem(sys.modules, "openai", fake_module)

    provider = DashScopeQAProvider(
        api_key=SecretStr("test-key"),
        base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        model_name="qwen-plus",
        temperature=0.0,
    )

    with pytest.raises(QAProviderConfigurationError) as exc_info:
        provider.generate_answer(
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

    assert str(exc_info.value) == OUTBOUND_PROXY_PRODUCT_ERROR_MESSAGE


def test_dashscope_qa_provider_preserves_chinese_answer_text(monkeypatch) -> None:
    class FakeChatCompletions:
        def create(self, **kwargs):
            del kwargs
            return SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        message=SimpleNamespace(
                            content='{"answer":"论文方法采用检索增强流程 [1]。","unsupported":false,"citation_ids":["[1]"]}'
                        )
                    )
                ]
            )

    class FakeOpenAI:
        def __init__(self, **kwargs) -> None:
            del kwargs
            self.chat = SimpleNamespace(completions=FakeChatCompletions())

    fake_module = ModuleType("openai")
    fake_module.OpenAI = FakeOpenAI
    monkeypatch.setitem(sys.modules, "openai", fake_module)

    provider = DashScopeQAProvider(
        api_key=SecretStr("test-key"),
        base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        model_name="qwen-plus",
        temperature=0.0,
    )

    result = provider.generate_answer(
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

    assert result.answer == "论文方法采用检索增强流程 [1]。"
    assert result.cited_citation_ids == ["[1]"]
