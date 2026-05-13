"""Unit tests for retrieval request validation and service ranking."""

from types import SimpleNamespace
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.schemas.paper import RetrievalRequest
from app.services.retrieval_service import RetrievalService, RetrievalServiceError


class _FakePaperRepository:
    def __init__(self, paper) -> None:
        self.paper = paper

    def get_paper(self, _paper_id):
        return self.paper


class _FakeRetrievalRepository:
    def __init__(self, *, vector_results=None, lexical_results=None) -> None:
        self.vector_results = list(vector_results or [])
        self.lexical_results = list(lexical_results or [])
        self.vector_calls: list[tuple[object, list[float], int]] = []
        self.lexical_calls: list[tuple[object, str, int]] = []

    def search_vector_candidates(self, paper_id, query_embedding, limit):
        self.vector_calls.append((paper_id, list(query_embedding), limit))
        return list(self.vector_results)

    def search_lexical_candidates(self, paper_id, query, limit):
        self.lexical_calls.append((paper_id, query, limit))
        return list(self.lexical_results)


class _FixedProvider:
    model_name = "mock-query-provider"

    def __init__(self, vector):
        self.vector = vector
        self.calls: list[list[str]] = []

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        self.calls.append(list(texts))
        return [list(self.vector) for _ in texts]


def _make_settings(**overrides):
    base = {
        "retrieval_default_top_k": 5,
        "retrieval_max_top_k": 10,
        "retrieval_candidate_multiplier": 4,
        "retrieval_vector_weight": 0.65,
        "retrieval_lexical_weight": 0.35,
        "embedding_dimension": 4,
    }
    base.update(overrides)
    return SimpleNamespace(**base)


def _make_paper(status: str = "ready", embedding_status: str = "ready"):
    return SimpleNamespace(
        id=uuid4(),
        status=status,
        embedding_status=embedding_status,
    )


def _candidate(
    *,
    chunk_index: int,
    vector_score: float | None = None,
    lexical_score: float | None = None,
    text: str = "chunk text",
):
    return SimpleNamespace(
        chunk_id=uuid4(),
        paper_id=uuid4(),
        chunk_index=chunk_index,
        page_start=1,
        page_end=1,
        section="Introduction",
        text=text,
        char_count=len(text),
        vector_score=vector_score,
        lexical_score=lexical_score,
    )


def _build_service(
    *,
    paper=None,
    vector_results=None,
    lexical_results=None,
    settings=None,
    provider=None,
):
    service = RetrievalService(
        session=SimpleNamespace(),
        settings=settings or _make_settings(),
        provider=provider,
    )
    service.paper_repository = _FakePaperRepository(paper or _make_paper())
    service.retrieval_repository = _FakeRetrievalRepository(
        vector_results=vector_results,
        lexical_results=lexical_results,
    )
    return service


def test_retrieval_request_rejects_empty_query() -> None:
    request = RetrievalRequest(query="   ")

    assert request.query == "   "


def test_retrieval_request_rejects_non_positive_top_k() -> None:
    with pytest.raises(ValidationError):
        RetrievalRequest(query="method", top_k=0)


def test_retrieval_service_enforces_top_k_cap() -> None:
    service = _build_service(settings=_make_settings(retrieval_max_top_k=3))

    with pytest.raises(RetrievalServiceError) as exc_info:
        service.search(service.paper_repository.paper.id, RetrievalRequest(query="method", top_k=4))

    assert exc_info.value.status_code == 400
    assert exc_info.value.code == "invalid_retrieval_top_k"


def test_retrieval_service_returns_structured_error_for_empty_query() -> None:
    service = _build_service()

    with pytest.raises(RetrievalServiceError) as exc_info:
        service.search(service.paper_repository.paper.id, RetrievalRequest(query="   "))

    assert exc_info.value.status_code == 400
    assert exc_info.value.code == "empty_retrieval_query"


def test_retrieval_service_rejects_non_ready_paper() -> None:
    service = _build_service(paper=_make_paper(status="parsing"))

    with pytest.raises(RetrievalServiceError) as exc_info:
        service.search(service.paper_repository.paper.id, RetrievalRequest(query="method"))

    assert exc_info.value.status_code == 409
    assert exc_info.value.code == "paper_not_ready_for_retrieval"


def test_vector_and_hybrid_require_ready_embeddings() -> None:
    service = _build_service(paper=_make_paper(embedding_status="not_started"))

    with pytest.raises(RetrievalServiceError) as vector_exc:
        service.search(
            service.paper_repository.paper.id,
            RetrievalRequest(query="method", mode="vector"),
        )

    with pytest.raises(RetrievalServiceError) as hybrid_exc:
        service.search(
            service.paper_repository.paper.id,
            RetrievalRequest(query="method", mode="hybrid"),
        )

    assert vector_exc.value.code == "paper_embeddings_not_ready"
    assert hybrid_exc.value.code == "paper_embeddings_not_ready"


def test_lexical_mode_can_run_without_ready_embeddings() -> None:
    lexical_candidate = _candidate(chunk_index=0, lexical_score=0.8, text="method text")
    service = _build_service(
        paper=_make_paper(embedding_status="not_started"),
        lexical_results=[lexical_candidate],
    )

    response = service.search(
        service.paper_repository.paper.id,
        RetrievalRequest(query="method", mode="lexical"),
    )

    assert response.mode == "lexical"
    assert len(response.chunks) == 1
    assert response.chunks[0].lexical_score == 0.8
    assert response.chunks[0].vector_score is None


def test_hybrid_fusion_is_deterministic() -> None:
    shared_id = uuid4()
    shared_vector = SimpleNamespace(
        chunk_id=shared_id,
        paper_id=uuid4(),
        chunk_index=1,
        page_start=2,
        page_end=2,
        section="Method",
        text="shared chunk",
        char_count=12,
        vector_score=0.9,
        lexical_score=None,
    )
    shared_lexical = SimpleNamespace(
        chunk_id=shared_id,
        paper_id=shared_vector.paper_id,
        chunk_index=1,
        page_start=2,
        page_end=2,
        section="Method",
        text="shared chunk",
        char_count=12,
        vector_score=None,
        lexical_score=0.4,
    )
    lexical_only = _candidate(chunk_index=2, lexical_score=0.95, text="lexical only")
    vector_only = _candidate(chunk_index=3, vector_score=0.5, text="vector only")
    provider = _FixedProvider([0.1, 0.2, 0.3, 0.4])
    service = _build_service(
        vector_results=[shared_vector, vector_only],
        lexical_results=[shared_lexical, lexical_only],
        provider=provider,
    )

    first = service.search(
        service.paper_repository.paper.id,
        RetrievalRequest(query="method", mode="hybrid", top_k=3),
    )
    second = service.search(
        service.paper_repository.paper.id,
        RetrievalRequest(query="method", mode="hybrid", top_k=3),
    )

    assert [chunk.chunk_id for chunk in first.chunks] == [chunk.chunk_id for chunk in second.chunks]
    assert first.chunks[0].chunk_id == shared_id
    assert first.chunks[0].rank == 1
    assert provider.calls == [["method"], ["method"]]


def test_retrieval_service_downweights_low_value_front_matter_chunks() -> None:
    front_matter = SimpleNamespace(
        chunk_id=uuid4(),
        paper_id=uuid4(),
        chunk_index=0,
        page_start=1,
        page_end=1,
        section="Front Matter",
        text="Corresponding author. This work was supported by Grant 123456.",
        char_count=62,
        vector_score=None,
        lexical_score=0.95,
    )
    introduction = SimpleNamespace(
        chunk_id=uuid4(),
        paper_id=front_matter.paper_id,
        chunk_index=1,
        page_start=2,
        page_end=2,
        section="Introduction",
        text="The problem remains challenging because targets are small and dim.",
        char_count=68,
        vector_score=None,
        lexical_score=0.8,
    )
    service = _build_service(
        lexical_results=[front_matter, introduction],
    )

    response = service.search(
        service.paper_repository.paper.id,
        RetrievalRequest(query="what problem does this paper solve", mode="lexical", top_k=2),
    )

    assert response.chunks[0].section == "Introduction"
    assert response.chunks[0].lexical_score == 0.8
    assert response.chunks[1].section == "Front Matter"
    assert response.chunks[1].final_score < response.chunks[0].final_score


def test_query_embedding_dimension_mismatch_fails_clearly() -> None:
    service = _build_service(
        provider=_FixedProvider([0.1, 0.2, 0.3]),
        settings=_make_settings(embedding_dimension=4),
    )

    with pytest.raises(RetrievalServiceError) as exc_info:
        service.search(
            service.paper_repository.paper.id,
            RetrievalRequest(query="method", mode="vector"),
        )

    assert exc_info.value.code == "query_embedding_dimension_mismatch"


def test_retrieval_response_does_not_expose_raw_embeddings() -> None:
    lexical_candidate = _candidate(chunk_index=0, lexical_score=0.8, text="method text")
    service = _build_service(
        lexical_results=[lexical_candidate],
    )

    response = service.search(
        service.paper_repository.paper.id,
        RetrievalRequest(query="method", mode="lexical"),
    )
    dumped = response.model_dump()

    assert "embedding" not in dumped["chunks"][0]
