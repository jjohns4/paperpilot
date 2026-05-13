"""Unit tests for embedding providers."""

import sys
from types import ModuleType, SimpleNamespace

import pytest
from pydantic import SecretStr, ValidationError

from app.core.config import Settings
from app.core.outbound_proxy import OUTBOUND_PROXY_PRODUCT_ERROR_MESSAGE
from app.providers.embedding_provider import (
    DashScopeEmbeddingProvider,
    EmbeddingProviderConfigurationError,
    EmbeddingProviderError,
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
    assert captured_client_kwargs[0]["api_key"] == "test-key"
    assert (
        captured_client_kwargs[0]["base_url"]
        == "https://dashscope.aliyuncs.com/compatible-mode/v1"
    )
    assert "http_client" in captured_client_kwargs[0]
    assert captured_calls == [
        {
            "model": "text-embedding-v4",
            "input": ["hello world"],
            "extra_body": {"dimension": 1536},
        }
    ]


def test_dashscope_embedding_provider_batches_requests_in_tens(monkeypatch) -> None:
    captured_calls: list[dict] = []
    texts = [f"text-{index}" for index in range(25)]

    class FakeEmbeddings:
        def create(self, **kwargs):
            captured_calls.append(kwargs)
            batch_texts = kwargs["input"]
            return SimpleNamespace(
                data=[
                    SimpleNamespace(embedding=[float(texts.index(text))] * 1536)
                    for text in batch_texts
                ],
            )

    class FakeOpenAI:
        def __init__(self, **kwargs) -> None:
            del kwargs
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

    vectors = provider.embed_texts(texts)

    assert len(vectors) == len(texts)
    assert [len(call["input"]) for call in captured_calls] == [10, 10, 5]
    assert all(len(call["input"]) <= 10 for call in captured_calls)
    assert [vector[0] for vector in vectors] == [float(index) for index in range(25)]


def test_dashscope_embedding_provider_preserves_provider_error(monkeypatch) -> None:
    class FakeEmbeddings:
        def __init__(self) -> None:
            self.call_count = 0

        def create(self, **kwargs):
            self.call_count += 1
            if self.call_count == 2:
                raise RuntimeError("batch size is invalid")
            batch_size = len(kwargs["input"])
            return SimpleNamespace(
                data=[SimpleNamespace(embedding=[0.1] * 1536) for _ in range(batch_size)],
            )

    class FakeOpenAI:
        def __init__(self, **kwargs) -> None:
            del kwargs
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

    with pytest.raises(EmbeddingProviderError) as exc_info:
        provider.embed_texts([f"text-{index}" for index in range(11)])

    assert "Embedding provider call failed: batch size is invalid" in str(exc_info.value)


def test_dashscope_embedding_provider_maps_proxy_configuration_error(monkeypatch) -> None:
    class FakeEmbeddings:
        def create(self, **kwargs):
            del kwargs
            raise RuntimeError("Unknown scheme for proxy URL URL('socks://127.0.0.1:7897/')")

    class FakeOpenAI:
        def __init__(self, **kwargs) -> None:
            del kwargs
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

    with pytest.raises(EmbeddingProviderConfigurationError) as exc_info:
        provider.embed_texts(["hello world"])

    assert str(exc_info.value) == OUTBOUND_PROXY_PRODUCT_ERROR_MESSAGE


def test_settings_reject_non_schema_locked_embedding_dimension() -> None:
    with pytest.raises(ValidationError) as exc_info:
        Settings(embedding_dimension=12)

    assert (
        "Stage 3A database schema uses pgvector vector(1536); changing dimensions requires a migration/model update."
        in str(exc_info.value)
    )
