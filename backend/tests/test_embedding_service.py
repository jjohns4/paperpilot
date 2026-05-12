"""Unit tests for embedding persistence service."""

from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.core.config import Settings
from app.services.embedding_service import EmbeddingService, EmbeddingServiceError


class _FakeSession:
    def __init__(self) -> None:
        self.added: list[object] = []
        self.commit_calls = 0
        self.refresh_calls = 0
        self.rollback_calls = 0

    def add(self, item: object) -> None:
        self.added.append(item)

    def commit(self) -> None:
        self.commit_calls += 1

    def refresh(self, _item: object) -> None:
        self.refresh_calls += 1

    def rollback(self) -> None:
        self.rollback_calls += 1


class _FakePaperRepository:
    def __init__(self, paper) -> None:
        self.paper = paper
        self.saved_papers: list[object] = []

    def get_paper(self, _paper_id):
        return self.paper

    def save_embedding_state(self, paper):
        self.saved_papers.append(
            SimpleNamespace(
                embedding_status=paper.embedding_status,
                embedding_error_message=paper.embedding_error_message,
                embedding_provider=paper.embedding_provider,
                embedding_model=paper.embedding_model,
                embedded_at=paper.embedded_at,
            )
        )
        return paper


class _FakeContentRepository:
    def __init__(self, chunks) -> None:
        self.chunks = chunks
        self.staged_chunks = None

    def list_chunks_by_paper(self, _paper_id):
        return self.chunks

    def stage_chunk_embedding_updates(self, chunks) -> None:
        self.staged_chunks = list(chunks)


class _FixedProvider:
    def __init__(self, dimension: int, model_name: str = "mock-fixed") -> None:
        self.dimension = dimension
        self.model_name = model_name

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [[float(index)] * self.dimension for index, _ in enumerate(texts, start=1)]


class _ExplodingProvider:
    model_name = "mock-error"

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        raise RuntimeError(f"provider failed for {len(texts)} texts")


def _make_ready_paper():
    return SimpleNamespace(
        id=uuid4(),
        status="ready",
        embedding_status="not_started",
        embedding_error_message=None,
        embedding_provider="stale-provider",
        embedding_model="stale-model",
        embedded_at=None,
    )


def _make_chunk(text: str):
    return SimpleNamespace(
        id=uuid4(),
        text=text,
        embedding=None,
        embedding_model=None,
        embedded_at=None,
    )


def test_embedding_service_rejects_paper_not_ready() -> None:
    paper = _make_ready_paper()
    paper.status = "parsing"
    session = _FakeSession()
    service = EmbeddingService(
        session=session,
        settings=SimpleNamespace(
            embedding_dimension=4,
            embedding_batch_size=2,
            embedding_provider="mock",
        ),
        provider=_FixedProvider(dimension=4),
    )
    service.paper_repository = _FakePaperRepository(paper)
    service.content_repository = _FakeContentRepository([])

    with pytest.raises(EmbeddingServiceError) as exc_info:
        service.embed_paper(paper.id)

    assert exc_info.value.status_code == 409


def test_prepare_embedding_job_does_not_initialize_dashscope_provider() -> None:
    paper = _make_ready_paper()
    session = _FakeSession()
    service = EmbeddingService(
        session=session,
        settings=Settings(
            embedding_provider="dashscope",
            embedding_dimension=1536,
            dashscope_api_key=None,
        ),
    )
    paper_repository = _FakePaperRepository(paper)
    service.paper_repository = paper_repository
    service.content_repository = _FakeContentRepository([])

    result = service.prepare_embedding_job(paper.id)

    assert result.embedding_status == "embedding"
    assert result.embedding_error_message is None
    assert result.embedding_provider is None
    assert result.embedding_model is None
    assert paper_repository.saved_papers[-1].embedding_status == "embedding"


def test_embedding_service_marks_failed_on_provider_error() -> None:
    paper = _make_ready_paper()
    session = _FakeSession()
    service = EmbeddingService(
        session=session,
        settings=SimpleNamespace(
            embedding_dimension=4,
            embedding_batch_size=2,
            embedding_provider="mock",
        ),
        provider=_ExplodingProvider(),
    )
    paper_repository = _FakePaperRepository(paper)
    service.paper_repository = paper_repository
    service.content_repository = _FakeContentRepository([_make_chunk("chunk one")])

    result = service.embed_paper(paper.id)

    assert session.rollback_calls == 1
    assert result.embedding_status == "failed"
    assert "provider failed" in (result.embedding_error_message or "")
    assert result.embedding_provider is None
    assert result.embedding_model is None
    assert paper_repository.saved_papers[-1].embedding_status == "failed"


def test_embedding_service_defers_missing_dashscope_key_failure_until_embed() -> None:
    paper = _make_ready_paper()
    session = _FakeSession()
    service = EmbeddingService(
        session=session,
        settings=Settings(
            embedding_provider="dashscope",
            embedding_dimension=1536,
            dashscope_api_key=None,
        ),
    )
    paper_repository = _FakePaperRepository(paper)
    service.paper_repository = paper_repository
    service.content_repository = _FakeContentRepository([_make_chunk("chunk one")])

    result = service.embed_paper(paper.id)

    assert session.rollback_calls == 1
    assert result.embedding_status == "failed"
    assert "DASHSCOPE_API_KEY" in (result.embedding_error_message or "")
    assert result.embedding_provider is None
    assert result.embedding_model is None
    assert paper_repository.saved_papers[-1].embedding_status == "failed"


def test_embedding_service_stores_embeddings_with_expected_dimension() -> None:
    paper = _make_ready_paper()
    chunks = [_make_chunk("chunk one"), _make_chunk("chunk two"), _make_chunk("   ")]
    session = _FakeSession()
    service = EmbeddingService(
        session=session,
        settings=SimpleNamespace(
            embedding_dimension=4,
            embedding_batch_size=2,
            embedding_provider="mock",
        ),
        provider=_FixedProvider(dimension=4, model_name="mock-fixed-4d"),
    )
    service.paper_repository = _FakePaperRepository(paper)
    content_repository = _FakeContentRepository(chunks)
    service.content_repository = content_repository

    result = service.embed_paper(paper.id)

    assert result.embedding_status == "ready"
    assert result.embedding_error_message is None
    assert result.embedding_provider == "mock"
    assert result.embedding_model == "mock-fixed-4d"
    assert session.commit_calls == 1
    assert content_repository.staged_chunks is not None
    assert len(content_repository.staged_chunks) == 2
    assert all(len(chunk.embedding) == 4 for chunk in content_repository.staged_chunks)
    assert all(chunk.embedding_model == "mock-fixed-4d" for chunk in content_repository.staged_chunks)
    assert chunks[2].embedding is None
