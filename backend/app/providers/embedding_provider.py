"""Embedding provider abstraction for PaperPilot chunk persistence."""

from __future__ import annotations

import hashlib
from typing import Protocol

from pydantic import SecretStr

from app.core.config import Settings
from app.core.outbound_proxy import (
    OUTBOUND_PROXY_PRODUCT_ERROR_MESSAGE,
    OutboundProxyConfigurationError,
    is_proxy_configuration_error,
)
from app.providers.http_client import build_openai_compatible_http_client


class EmbeddingProvider(Protocol):
    """Provider interface for turning texts into embedding vectors."""

    model_name: str

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Return one embedding vector per input text."""


class EmbeddingProviderConfigurationError(RuntimeError):
    """Raised when an embedding provider is selected without valid config."""


class EmbeddingProviderError(RuntimeError):
    """Raised when an embedding provider call fails or returns invalid data."""


def _resolve_api_key(api_key: SecretStr | str | None) -> str:
    if isinstance(api_key, SecretStr):
        return api_key.get_secret_value().strip()
    return str(api_key or "").strip()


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


class _OpenAICompatibleEmbeddingProvider:
    """Shared embedding provider for OpenAI-compatible embedding APIs."""

    def __init__(
        self,
        api_key: SecretStr | str | None,
        base_url: str | None,
        model_name: str,
        dimension: int,
        missing_key_message: str,
        provider_label: str,
        outbound_proxy: str | None = None,
        trust_env_proxy: bool = False,
    ) -> None:
        resolved_api_key = _resolve_api_key(api_key)

        if not resolved_api_key:
            raise EmbeddingProviderConfigurationError(missing_key_message)

        try:
            from openai import OpenAI
        except ImportError as exc:
            raise EmbeddingProviderConfigurationError(
                f"The openai package is required when EMBEDDING_PROVIDER={provider_label}.",
            ) from exc

        client_kwargs = {"api_key": resolved_api_key}
        if base_url is not None:
            client_kwargs["base_url"] = base_url
        try:
            client_kwargs["http_client"] = build_openai_compatible_http_client(
                outbound_proxy=outbound_proxy,
                trust_env_proxy=trust_env_proxy,
            )
        except OutboundProxyConfigurationError as exc:
            raise EmbeddingProviderConfigurationError(str(exc)) from exc

        self.dimension = dimension
        self.model_name = model_name
        self._client = OpenAI(**client_kwargs)

    def _embed_batch(self, texts: list[str]) -> list[list[float]]:
        try:
            response = self._client.embeddings.create(
                model=self.model_name,
                input=texts,
                extra_body={"dimension": self.dimension},
            )
        except Exception as exc:
            if is_proxy_configuration_error(exc):
                raise EmbeddingProviderConfigurationError(
                    OUTBOUND_PROXY_PRODUCT_ERROR_MESSAGE,
                ) from exc
            raise EmbeddingProviderError(
                f"Embedding provider call failed: {exc}",
            ) from exc

        vectors = [item.embedding for item in response.data]
        if len(vectors) != len(texts):
            raise EmbeddingProviderError(
                "Embedding provider returned a mismatched number of vectors.",
            )
        if any(len(vector) != self.dimension for vector in vectors):
            raise EmbeddingProviderError(
                f"Embedding dimension mismatch: expected {self.dimension}.",
            )
        return vectors

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []

        return self._embed_batch(texts)


class DashScopeEmbeddingProvider(_OpenAICompatibleEmbeddingProvider):
    """DashScope-backed embedding provider using OpenAI-compatible embeddings."""

    MAX_BATCH_SIZE = 10

    def __init__(
        self,
        api_key: SecretStr | str | None,
        base_url: str,
        model_name: str,
        dimension: int,
        outbound_proxy: str | None = None,
        trust_env_proxy: bool = False,
    ) -> None:
        super().__init__(
            api_key=api_key,
            base_url=base_url,
            model_name=model_name,
            dimension=dimension,
            missing_key_message=(
                "DASHSCOPE_API_KEY is required when EMBEDDING_PROVIDER=dashscope."
            ),
            provider_label="dashscope",
            outbound_proxy=outbound_proxy,
            trust_env_proxy=trust_env_proxy,
        )

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []

        vectors: list[list[float]] = []
        for batch_start in range(0, len(texts), self.MAX_BATCH_SIZE):
            batch = texts[batch_start : batch_start + self.MAX_BATCH_SIZE]
            vectors.extend(self._embed_batch(batch))
        return vectors


class OpenAIEmbeddingProvider(_OpenAICompatibleEmbeddingProvider):
    """Optional OpenAI embedding compatibility provider."""

    def __init__(
        self,
        api_key: SecretStr | str | None,
        model_name: str,
        dimension: int,
        outbound_proxy: str | None = None,
        trust_env_proxy: bool = False,
    ) -> None:
        super().__init__(
            api_key=api_key,
            base_url=None,
            model_name=model_name,
            dimension=dimension,
            missing_key_message=(
                "OPENAI_API_KEY must be configured when EMBEDDING_PROVIDER=openai."
            ),
            provider_label="openai",
            outbound_proxy=outbound_proxy,
            trust_env_proxy=trust_env_proxy,
        )


def get_embedding_provider(settings: Settings) -> EmbeddingProvider:
    """Instantiate the configured embedding provider."""

    provider_name = settings.embedding_provider.strip().lower()
    if provider_name == "mock":
        return MockEmbeddingProvider(settings.embedding_dimension)
    if provider_name == "dashscope":
        return DashScopeEmbeddingProvider(
            api_key=settings.dashscope_api_key,
            base_url=settings.dashscope_base_url,
            model_name=settings.embedding_model,
            dimension=settings.embedding_dimension,
            outbound_proxy=settings.paperpilot_outbound_proxy,
            trust_env_proxy=settings.paperpilot_trust_env_proxy,
        )
    if provider_name == "openai":
        return OpenAIEmbeddingProvider(
            api_key=settings.openai_api_key,
            model_name=settings.embedding_model,
            dimension=settings.embedding_dimension,
            outbound_proxy=settings.paperpilot_outbound_proxy,
            trust_env_proxy=settings.paperpilot_trust_env_proxy,
        )
    raise EmbeddingProviderConfigurationError(
        f"Unsupported EMBEDDING_PROVIDER value: {settings.embedding_provider}",
    )
