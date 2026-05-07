"""Unit tests for grounded QA providers."""

from pydantic import SecretStr

from app.providers.qa_provider import (
    MockQAProvider,
    OpenAIQAProvider,
    QAEvidenceBlock,
    QAProviderConfigurationError,
)
from app.rag.qa_prompting import UNSUPPORTED_ANSWER_TEXT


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
    assert first.cited_citation_ids == ["[1]"]


def test_openai_qa_provider_requires_api_key() -> None:
    try:
        OpenAIQAProvider(
            api_key=SecretStr(""),
            model_name="gpt-5.5",
            temperature=0.0,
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
