"""Embedding provider abstraction for PaperPilot chunk persistence."""

from __future__ import annotations

import hashlib
from typing import Protocol

from pydantic import SecretStr

from app.core.config import Settings


class EmbeddingProvider(Protocol):
    """Provider interface for turning texts into embedding vectors."""

    model_name: str

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Return one embedding vector per input text."""


class EmbeddingProviderConfigurationError(RuntimeError):
    """Raised when an embedding provider is selected without valid config."""


class EmbeddingProviderError(RuntimeError):
    """Raised when an embedding provider call fails or returns invalid data."""


class MockEmbeddingProvider:
    """Deterministic offline embedding provider for tests and local development."""

    def __init__(self, dimension: int) -> None:
        self.dimension = dimension
        self.model_name = f"mock-embedding-{dimension}d"

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []

        vectors: list[list[float]] = []
        for text in texts:
            seed = hashlib.sha256(text.encode("utf-8")).digest()
            vector = [
                ((seed[index % len(seed)] / 255.0) * 2.0) - 1.0
                for index in range(self.dimension)
            ]
            vectors.append(vector)
        return vectors


class OpenAIEmbeddingProvider:
    """OpenAI-backed embedding provider using the configured embedding model."""

    def __init__(
        self,
        api_key: SecretStr | str | None,
        model_name: str,
    ) -> None:
        if isinstance(api_key, SecretStr):
            resolved_api_key = api_key.get_secret_value().strip()
        else:
            resolved_api_key = str(api_key or "").strip()

        if not resolved_api_key:
            raise EmbeddingProviderConfigurationError(
                "OPENAI_API_KEY must be configured when EMBEDDING_PROVIDER=openai.",
            )

        try:
            from openai import OpenAI
        except ImportError as exc:
            raise EmbeddingProviderConfigurationError(
                "The openai package is required when EMBEDDING_PROVIDER=openai.",
            ) from exc

        self.model_name = model_name
        self._client = OpenAI(api_key=resolved_api_key)

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []

        try:
            response = self._client.embeddings.create(
                model=self.model_name,
                input=texts,
            )
        except Exception as exc:
            raise EmbeddingProviderError(
                f"Embedding provider call failed: {exc}",
            ) from exc

        vectors = [item.embedding for item in response.data]
        if len(vectors) != len(texts):
            raise EmbeddingProviderError(
                "Embedding provider returned a mismatched number of vectors.",
            )
        return vectors


def get_embedding_provider(settings: Settings) -> EmbeddingProvider:
    """Instantiate the configured embedding provider."""

    provider_name = settings.embedding_provider.strip().lower()
    if provider_name == "mock":
        return MockEmbeddingProvider(settings.embedding_dimension)
    if provider_name == "openai":
        return OpenAIEmbeddingProvider(
            api_key=settings.openai_api_key,
            model_name=settings.openai_embedding_model,
        )
    raise EmbeddingProviderConfigurationError(
        f"Unsupported EMBEDDING_PROVIDER value: {settings.embedding_provider}",
    )
