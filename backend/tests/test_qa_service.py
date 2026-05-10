"""Unit tests for grounded QA service behavior."""

from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.core.config import Settings
from app.providers.qa_provider import QAProviderResult
from app.schemas.paper import QARequest, RetrievedChunk, RetrievalResponse
from app.rag.qa_prompting import UNSUPPORTED_ANSWER_TEXT
from app.services.qa_service import QAService, QAServiceError


class _FakeRetrievalService:
    def __init__(self, response: RetrievalResponse) -> None:
        self.response = response
        self.calls: list[tuple[object, object]] = []

    def search(self, paper_id, request):
        self.calls.append((paper_id, request))
        return self.response


class _FixedQAProvider:
    def __init__(self, result: QAProviderResult) -> None:
        self.result = result
        self.calls: list[tuple[str, list[object]]] = []

    def generate_answer(self, question: str, evidence_blocks: list[object]) -> QAProviderResult:
        self.calls.append((question, list(evidence_blocks)))
        return self.result


def _make_settings(**overrides):
    base = {
        "qa_max_context_chunks": 5,
        "qa_max_context_chars": 8000,
    }
    base.update(overrides)
    return SimpleNamespace(**base)


def _retrieved_chunk(
    *,
    chunk_index: int,
    page_start: int = 1,
    page_end: int = 1,
    text: str = "retrieved evidence chunk",
    rank: int = 1,
) -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id=uuid4(),
        paper_id=uuid4(),
        chunk_index=chunk_index,
        page_start=page_start,
        page_end=page_end,
        section="Method",
        text=text,
        char_count=len(text),
        vector_score=0.8,
        lexical_score=0.4,
        final_score=0.9,
        rank=rank,
    )


def _retrieval_response(chunks: list[RetrievedChunk], *, top_k: int = 5) -> RetrievalResponse:
    paper_id = chunks[0].paper_id if chunks else uuid4()
    return RetrievalResponse(
        paper_id=paper_id,
        query="What method is used?",
        mode="hybrid",
        top_k=top_k,
        chunks=chunks,
    )


def test_qa_service_rejects_empty_query() -> None:
    service = QAService(
        session=SimpleNamespace(),
        settings=_make_settings(),
        retrieval_service=_FakeRetrievalService(_retrieval_response([])),
        provider=_FixedQAProvider(
            QAProviderResult(answer="unused", unsupported=True, cited_citation_ids=[]),
        ),
    )

    with pytest.raises(QAServiceError) as exc_info:
        service.ask_question(uuid4(), QARequest(query="   "))

    assert exc_info.value.status_code == 400
    assert exc_info.value.code == "empty_qa_query"


def test_qa_service_returns_unsupported_when_retrieval_returns_no_chunks() -> None:
    retrieval_service = _FakeRetrievalService(_retrieval_response([]))
    provider = _FixedQAProvider(
        QAProviderResult(answer="unused", unsupported=False, cited_citation_ids=["[1]"]),
    )
    service = QAService(
        session=SimpleNamespace(),
        settings=_make_settings(),
        retrieval_service=retrieval_service,
        provider=provider,
    )

    answer = service.ask_question(uuid4(), QARequest(query="What method is used?"))

    assert answer.unsupported is True
    assert answer.answer == UNSUPPORTED_ANSWER_TEXT
    assert answer.citations == []
    assert provider.calls == []


def test_qa_service_includes_citations_only_from_retrieved_chunks() -> None:
    chunks = [
        _retrieved_chunk(chunk_index=0, text="The method uses grounded retrieval.", rank=1),
        _retrieved_chunk(chunk_index=1, text="A second chunk supports the method.", rank=2),
    ]
    retrieval_service = _FakeRetrievalService(_retrieval_response(chunks))
    provider = _FixedQAProvider(
        QAProviderResult(
            answer="The method uses grounded retrieval [1].",
            unsupported=False,
            cited_citation_ids=["[1]", "[999]"],
        ),
    )
    service = QAService(
        session=SimpleNamespace(),
        settings=_make_settings(),
        retrieval_service=retrieval_service,
        provider=provider,
    )

    answer = service.ask_question(uuid4(), QARequest(query="What method is used?"))

    assert answer.unsupported is False
    assert len(answer.citations) == 1
    assert answer.citations[0].citation_id == "[1]"
    assert answer.citations[0].chunk_id == chunks[0].chunk_id


def test_qa_service_does_not_expose_raw_embeddings() -> None:
    chunks = [_retrieved_chunk(chunk_index=0, text="The method uses grounded retrieval.")]
    service = QAService(
        session=SimpleNamespace(),
        settings=_make_settings(),
        retrieval_service=_FakeRetrievalService(_retrieval_response(chunks)),
        provider=_FixedQAProvider(
            QAProviderResult(
                answer="The method uses grounded retrieval [1].",
                unsupported=False,
                cited_citation_ids=["[1]"],
            ),
        ),
    )

    answer = service.ask_question(uuid4(), QARequest(query="What method is used?"))
    dumped = answer.model_dump()

    assert "embedding" not in dumped["evidence_chunks"][0]


def test_qa_service_respects_context_chunk_and_char_limits() -> None:
    chunks = [
        _retrieved_chunk(chunk_index=0, text="A" * 80, rank=1),
        _retrieved_chunk(chunk_index=1, text="B" * 80, rank=2),
        _retrieved_chunk(chunk_index=2, text="C" * 80, rank=3),
    ]
    provider = _FixedQAProvider(
        QAProviderResult(
            answer="Supported answer [1].",
            unsupported=False,
            cited_citation_ids=["[1]"],
        ),
    )
    service = QAService(
        session=SimpleNamespace(),
        settings=_make_settings(qa_max_context_chunks=3, qa_max_context_chars=120),
        retrieval_service=_FakeRetrievalService(_retrieval_response(chunks, top_k=3)),
        provider=provider,
    )

    answer = service.ask_question(uuid4(), QARequest(query="What method is used?", top_k=3))

    assert len(provider.calls) == 1
    passed_blocks = provider.calls[0][1]
    assert len(passed_blocks) == 2
    assert sum(len(block.text) for block in passed_blocks) <= 120
    assert len(passed_blocks[1].text) == 40
    assert len(answer.evidence_chunks) == 2
    assert answer.evidence_chunks[0].text == chunks[0].text


def test_qa_service_returns_unsupported_when_provider_returns_no_valid_citations() -> None:
    chunks = [_retrieved_chunk(chunk_index=0, text="The method uses grounded retrieval.")]
    service = QAService(
        session=SimpleNamespace(),
        settings=_make_settings(),
        retrieval_service=_FakeRetrievalService(_retrieval_response(chunks)),
        provider=_FixedQAProvider(
            QAProviderResult(
                answer="Unsupported citation [9].",
                unsupported=False,
                cited_citation_ids=["[9]"],
            ),
        ),
    )

    answer = service.ask_question(uuid4(), QARequest(query="What method is used?"))

    assert answer.unsupported is True
    assert answer.answer == UNSUPPORTED_ANSWER_TEXT


def test_qa_service_returns_unsupported_for_invalid_inline_citation_markers() -> None:
    chunks = [_retrieved_chunk(chunk_index=0, text="The method uses grounded retrieval.")]
    service = QAService(
        session=SimpleNamespace(),
        settings=_make_settings(),
        retrieval_service=_FakeRetrievalService(_retrieval_response(chunks)),
        provider=_FixedQAProvider(
            QAProviderResult(
                answer="The method uses grounded retrieval [1] and something else [999].",
                unsupported=False,
                cited_citation_ids=["[1]", "[999]"],
            ),
        ),
    )

    answer = service.ask_question(uuid4(), QARequest(query="What method is used?"))

    assert answer.unsupported is True
    assert answer.answer == UNSUPPORTED_ANSWER_TEXT
    assert answer.citations == []


def test_qa_service_defers_missing_dashscope_key_failure_until_provider_use() -> None:
    chunks = [_retrieved_chunk(chunk_index=0, text="The method uses grounded retrieval.")]
    service = QAService(
        session=SimpleNamespace(),
        settings=Settings(
            _env_file=None,
            qa_provider="dashscope",
            dashscope_api_key=None,
        ),
        retrieval_service=_FakeRetrievalService(_retrieval_response(chunks)),
    )

    with pytest.raises(QAServiceError) as exc_info:
        service.ask_question(uuid4(), QARequest(query="What method is used?"))

    assert exc_info.value.code == "qa_provider_unavailable"
    assert str(exc_info.value) == "DASHSCOPE_API_KEY is required when QA_PROVIDER=dashscope."
