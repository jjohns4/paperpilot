"""Unit tests for embedding providers."""

import sys
from types import ModuleType, SimpleNamespace

import pytest
from pydantic import SecretStr, ValidationError

from app.core.config import Settings
from app.providers.embedding_provider import (
    DashScopeEmbeddingProvider,
    EmbeddingProviderConfigurationError,
    MockEmbeddingProvider,
    get_embedding_provider,
)


def test_mock_embedding_provider_is_deterministic() -> None:
    provider = MockEmbeddingProvider(dimension=8)

    first = provider.embed_texts(["hello world"])
    second = provider.embed_texts(["hello world"])

    assert first == second
    assert len(first[0]) == 8


def test_mock_embedding_provider_supports_custom_direct_dimension() -> None:
    provider = MockEmbeddingProvider(dimension=12)

    vector = provider.embed_texts(["direct dimension"])[0]
    assert len(vector) == 12


def test_get_embedding_provider_uses_schema_locked_dimension() -> None:
    provider = get_embedding_provider(
        Settings(embedding_provider="mock", embedding_dimension=1536),
    )

    vector = provider.embed_texts(["schema locked dimension"])[0]
    assert len(vector) == 1536


def test_dashscope_embedding_provider_requires_api_key() -> None:
    try:
        DashScopeEmbeddingProvider(
            api_key=SecretStr(""),
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
            model_name="text-embedding-v4",
            dimension=1536,
        )
    except EmbeddingProviderConfigurationError as exc:
        assert str(exc) == "DASHSCOPE_API_KEY is required when EMBEDDING_PROVIDER=dashscope."
    else:
        raise AssertionError("Expected missing API key to raise configuration error.")


def test_dashscope_embedding_provider_sends_schema_locked_dimension(monkeypatch) -> None:
    captured_client_kwargs: list[dict] = []
    captured_calls: list[dict] = []

    class FakeEmbeddings:
        def create(self, **kwargs):
            captured_calls.append(kwargs)
            return SimpleNamespace(
                data=[SimpleNamespace(embedding=[0.1] * 1536)],
            )

    class FakeOpenAI:
        def __init__(self, **kwargs) -> None:
            captured_client_kwargs.append(kwargs)
            self.embeddings = FakeEmbeddings()

    fake_module = ModuleType("openai")
    fake_module.OpenAI = FakeOpenAI
    monkeypatch.setitem(sys.modules, "openai", fake_module)

    provider = DashScopeEmbeddingProvider(
        api_key=SecretStr("test-key"),
        base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        model_name="text-embedding-v4",
        dimension=1536,
    )

    vectors = provider.embed_texts(["hello world"])

    assert len(vectors) == 1
    assert len(vectors[0]) == 1536
    assert captured_client_kwargs == [
        {
            "api_key": "test-key",
            "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        }
    ]
    assert captured_calls == [
        {
            "model": "text-embedding-v4",
            "input": ["hello world"],
            "extra_body": {"dimension": 1536},
        }
    ]


def test_settings_reject_non_schema_locked_embedding_dimension() -> None:
    with pytest.raises(ValidationError) as exc_info:
        Settings(embedding_dimension=12)

    assert (
        "Stage 3A database schema uses pgvector vector(1536); changing dimensions requires a migration/model update."
        in str(exc_info.value)
    )
