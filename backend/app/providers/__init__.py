"""External provider abstractions for PaperPilot backend."""

from app.providers.embedding_provider import (
    EmbeddingProvider,
    EmbeddingProviderConfigurationError,
    EmbeddingProviderError,
    MockEmbeddingProvider,
    OpenAIEmbeddingProvider,
    get_embedding_provider,
)
from app.providers.qa_provider import (
    QAEvidenceBlock,
    QAProvider,
    QAProviderConfigurationError,
    QAProviderError,
    QAProviderResult,
    MockQAProvider,
    OpenAIQAProvider,
    get_qa_provider,
)

__all__ = [
    "EmbeddingProvider",
    "EmbeddingProviderConfigurationError",
    "EmbeddingProviderError",
    "MockEmbeddingProvider",
    "OpenAIEmbeddingProvider",
    "get_embedding_provider",
    "QAEvidenceBlock",
    "QAProvider",
    "QAProviderConfigurationError",
    "QAProviderError",
    "QAProviderResult",
    "MockQAProvider",
    "OpenAIQAProvider",
    "get_qa_provider",
]
