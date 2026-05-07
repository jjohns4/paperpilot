"""Unit tests for embedding providers."""

import pytest
from pydantic import SecretStr, ValidationError

from app.core.config import Settings
from app.providers.embedding_provider import (
    EmbeddingProviderConfigurationError,
    MockEmbeddingProvider,
    OpenAIEmbeddingProvider,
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


def test_openai_embedding_provider_requires_api_key() -> None:
    try:
        OpenAIEmbeddingProvider(api_key=SecretStr(""), model_name="text-embedding-3-small")
    except EmbeddingProviderConfigurationError as exc:
        assert "OPENAI_API_KEY" in str(exc)
    else:
        raise AssertionError("Expected missing API key to raise configuration error.")


def test_settings_reject_non_schema_locked_embedding_dimension() -> None:
    with pytest.raises(ValidationError) as exc_info:
        Settings(embedding_dimension=12)

    assert (
        "Stage 3A database schema uses pgvector vector(1536); changing dimensions requires a migration/model update."
        in str(exc_info.value)
    )
