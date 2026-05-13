"""Embedding persistence flow for parsed paper chunks."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.paper import Paper
from app.models.paper_chunk import PaperChunk
from app.providers.embedding_provider import (
    EmbeddingProvider,
    EmbeddingProviderConfigurationError,
    EmbeddingProviderError,
    get_embedding_provider,
)
from app.repositories.paper_content_repository import PaperContentRepository
from app.repositories.paper_repository import PaperRepository


class EmbeddingServiceError(ValueError):
    """Structured service error for precondition failures."""

    def __init__(self, code: str, message: str, status_code: int) -> None:
        super().__init__(message)
        self.code = code
        self.status_code = status_code


class EmbeddingService:
    """Service for embedding parsed chunks and persisting vectors."""

    def __init__(
        self,
        session: Session,
        settings: Settings,
        provider: EmbeddingProvider | None = None,
    ) -> None:
        self.session = session
        self.settings = settings
        self.paper_repository = PaperRepository(session)
        self.content_repository = PaperContentRepository(session)
        self._provider = provider

    def _get_provider(self) -> EmbeddingProvider:
        """Lazily instantiate the configured embedding provider."""

        if self._provider is None:
            self._provider = get_embedding_provider(self.settings)
        return self._provider

    def _mark_failed(self, paper: Paper, message: str) -> Paper:
        paper.embedding_status = "failed"
        paper.embedding_error_message = message
        paper.embedding_provider = None
        paper.embedding_model = None
        paper.embedded_at = None
        return self.paper_repository.save_embedding_state(paper)

    def prepare_embedding_job(self, paper_id: UUID) -> Paper:
        """Validate a paper and mark it as embedding before queueing."""

        paper = self.paper_repository.get_paper(paper_id)
        if paper is None:
            raise EmbeddingServiceError(
                "paper_not_found",
                f"Paper {paper_id} was not found.",
                404,
            )

        if paper.status != "ready":
            raise EmbeddingServiceError(
                "paper_not_ready_for_embedding",
                "Paper parsing must be ready before embeddings can be queued.",
                409,
            )

        paper.embedding_status = "embedding"
        paper.embedding_error_message = None
        paper.embedding_provider = None
        paper.embedding_model = None
        paper.embedded_at = None
        return self.paper_repository.save_embedding_state(paper)

    def mark_enqueue_failed(self, paper_id: UUID, message: str) -> Paper:
        """Persist a queue-enqueue failure after a paper was marked embedding."""

        paper = self.paper_repository.get_paper(paper_id)
        if paper is None:
            raise EmbeddingServiceError(
                "paper_not_found",
                f"Paper {paper_id} was not found.",
                404,
            )
        return self._mark_failed(paper, message)

    def embed_paper(self, paper_id: UUID) -> Paper:
        """Generate and persist chunk embeddings for a parsed paper."""

        paper = self.paper_repository.get_paper(paper_id)
        if paper is None:
            raise EmbeddingServiceError(
                "paper_not_found",
                f"Paper {paper_id} was not found.",
                404,
            )

        if paper.status != "ready":
            raise EmbeddingServiceError(
                "paper_not_ready_for_embedding",
                "Paper parsing must be ready before embeddings can run.",
                409,
            )

        if paper.embedding_status != "embedding":
            paper.embedding_status = "embedding"
            paper.embedding_error_message = None
            paper.embedding_provider = None
            paper.embedding_model = None
            paper.embedded_at = None
            paper = self.paper_repository.save_embedding_state(paper)

        chunks = self.content_repository.list_chunks_by_paper(paper.id)
        embeddable_chunks = [chunk for chunk in chunks if chunk.text.strip()]
        if not embeddable_chunks:
            return self._mark_failed(
                paper,
                "No non-empty chunks are available for embedding.",
            )

        try:
            provider = self._get_provider()
            embedded_at = datetime.now(timezone.utc)
            batch_size = max(1, self.settings.embedding_batch_size)

            for batch_start in range(0, len(embeddable_chunks), batch_size):
                batch = embeddable_chunks[batch_start : batch_start + batch_size]
                vectors = provider.embed_texts([chunk.text for chunk in batch])

                if len(vectors) != len(batch):
                    raise EmbeddingProviderError(
                        "Embedding provider returned a mismatched number of vectors.",
                    )

                for chunk, vector in zip(batch, vectors, strict=True):
                    if len(vector) != self.settings.embedding_dimension:
                        raise EmbeddingProviderError(
                            f"Embedding dimension mismatch: expected {self.settings.embedding_dimension}, got {len(vector)}.",
                        )
                    chunk.embedding = vector
                    chunk.embedding_model = provider.model_name
                    chunk.embedded_at = embedded_at

            self.content_repository.stage_chunk_embedding_updates(embeddable_chunks)
            configured_provider = getattr(self.settings, "embedding_provider", "unknown")
            paper.embedding_status = "ready"
            paper.embedding_error_message = None
            if isinstance(configured_provider, str) and configured_provider.strip():
                paper.embedding_provider = configured_provider.strip().lower()
            else:
                paper.embedding_provider = "unknown"
            paper.embedding_model = provider.model_name
            paper.embedded_at = embedded_at
            self.session.add(paper)
            self.session.commit()
            self.session.refresh(paper)
            return paper
        except SQLAlchemyError:
            self.session.rollback()
            try:
                self._mark_failed(
                    paper,
                    "Database operation failed while persisting embeddings.",
                )
            except SQLAlchemyError:
                self.session.rollback()
            raise
        except EmbeddingProviderConfigurationError as exc:
            self.session.rollback()
            return self._mark_failed(paper, str(exc))
        except EmbeddingProviderError as exc:
            self.session.rollback()
            return self._mark_failed(paper, str(exc))
        except Exception as exc:
            self.session.rollback()
            return self._mark_failed(paper, f"Embedding failed: {exc}")
