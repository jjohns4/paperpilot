"""Tests for lightweight retrieval evaluation helpers."""

import json
from pathlib import Path
from uuid import uuid4

import pytest

from app.schemas.paper import RetrievalResponse, RetrievedChunk
from scripts.eval_retrieval import (
    RetrievalQuestion,
    aggregate_mode_results,
    build_question_result,
    build_report,
    chunk_index_hits_gold,
    load_questions,
    page_range_hits_gold,
    validate_top_k,
)


class _FakeRetrievalService:
    def __init__(self, responses: dict[tuple[str, str], RetrievalResponse]) -> None:
        self.responses = responses

    def search(self, _paper_id, request):
        return self.responses[(request.mode, request.query)]


def _response_for(
    *,
    query: str,
    mode: str,
    chunks: list[RetrievedChunk],
) -> RetrievalResponse:
    return RetrievalResponse(
        paper_id=uuid4(),
        query=query,
        mode=mode,
        top_k=5,
        chunks=chunks,
    )


def _chunk(
    *,
    rank: int,
    chunk_index: int,
    page_start: int,
    page_end: int,
    final_score: float,
    vector_score: float | None = None,
    lexical_score: float | None = None,
    text: str = "chunk text",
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
        vector_score=vector_score,
        lexical_score=lexical_score,
        final_score=final_score,
        rank=rank,
    )


def test_load_questions_reads_valid_json(tmp_path: Path) -> None:
    question_path = tmp_path / "questions.json"
    question_path.write_text(
        json.dumps(
            [
                {
                    "id": "q1",
                    "query": "What method is used?",
                    "gold_pages": [1],
                    "gold_chunk_indices": [0],
                }
            ]
        ),
        encoding="utf-8",
    )

    questions = load_questions(question_path)

    assert len(questions) == 1
    assert questions[0].id == "q1"
    assert questions[0].gold_pages == [1]


def test_load_questions_rejects_empty_question_set(tmp_path: Path) -> None:
    question_path = tmp_path / "questions.json"
    question_path.write_text("[]", encoding="utf-8")

    with pytest.raises(ValueError) as exc_info:
        load_questions(question_path)

    assert str(exc_info.value) == "Retrieval question file must contain at least one question."


def test_page_range_hits_gold_detects_overlap() -> None:
    assert page_range_hits_gold(2, 4, [4, 7]) is True
    assert page_range_hits_gold(2, 4, [1, 5]) is False


def test_chunk_index_hits_gold_handles_optional_gold_chunks() -> None:
    assert chunk_index_hits_gold(3, [1, 3]) is True
    assert chunk_index_hits_gold(3, [1, 2]) is False
    assert chunk_index_hits_gold(3, None) is None


def test_validate_top_k_rejects_non_positive_values() -> None:
    with pytest.raises(ValueError) as exc_info:
        validate_top_k(0)

    assert str(exc_info.value) == "top_k must be positive."


def test_aggregate_mode_results_computes_expected_metrics() -> None:
    question_results = [
        {
            "id": "q1",
            "query": "one",
            "gold_pages": [1],
            "gold_chunk_indices": [0],
            "mode": "hybrid",
            "hit_gold_page": True,
            "hit_gold_chunk": True,
            "returned_chunks": [{"final_score": 0.9}],
        },
        {
            "id": "q2",
            "query": "two",
            "gold_pages": [2],
            "gold_chunk_indices": None,
            "mode": "hybrid",
            "hit_gold_page": False,
            "hit_gold_chunk": None,
            "returned_chunks": [],
        },
    ]

    metrics = aggregate_mode_results("hybrid", question_results)

    assert metrics["retrieved_non_empty_count"] == 1
    assert metrics["retrieved_non_empty_rate"] == 0.5
    assert metrics["gold_page_hit_at_k"] == 1
    assert metrics["gold_page_hit_rate_at_k"] == 0.5
    assert metrics["chunk_recall_at_k"] == 1.0
    assert metrics["chunk_recall_question_count"] == 1
    assert metrics["avg_returned_chunks"] == 0.5
    assert metrics["avg_top_final_score"] == 0.9


def test_build_question_result_does_not_include_raw_embeddings() -> None:
    question = RetrievalQuestion(
        id="q1",
        query="What method is used?",
        gold_pages=[1],
        gold_chunk_indices=[0],
    )
    response = _response_for(
        query=question.query,
        mode="hybrid",
        chunks=[
            _chunk(
                rank=1,
                chunk_index=0,
                page_start=1,
                page_end=1,
                final_score=0.9,
                vector_score=0.8,
                lexical_score=0.4,
                text="A" * 300,
            )
        ],
    )

    result = build_question_result(question, "hybrid", response)

    assert result["hit_gold_page"] is True
    assert result["hit_gold_chunk"] is True
    assert "embedding" not in result["returned_chunks"][0]
    assert len(result["returned_chunks"][0]["text_preview"]) == 220


def test_load_questions_raises_clear_error_for_invalid_format(tmp_path: Path) -> None:
    question_path = tmp_path / "questions.json"
    question_path.write_text(
        json.dumps(
            [
                {
                    "id": "q1",
                    "query": "What method is used?",
                    "gold_pages": [],
                }
            ]
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError) as exc_info:
        load_questions(question_path)

    assert "Invalid retrieval question format" in str(exc_info.value)


def test_build_report_aggregates_modes() -> None:
    paper_id = uuid4()
    question = RetrievalQuestion(
        id="q1",
        query="What method is used?",
        gold_pages=[1],
        gold_chunk_indices=[0],
    )
    hybrid_response = _response_for(
        query=question.query,
        mode="hybrid",
        chunks=[
            _chunk(
                rank=1,
                chunk_index=0,
                page_start=1,
                page_end=1,
                final_score=0.9,
                vector_score=0.8,
                lexical_score=0.4,
            )
        ],
    )
    lexical_response = _response_for(
        query=question.query,
        mode="lexical",
        chunks=[],
    )
    service = _FakeRetrievalService(
        {
            ("hybrid", question.query): hybrid_response,
            ("lexical", question.query): lexical_response,
        }
    )

    report = build_report(service, paper_id, [question], ["hybrid", "lexical"], 5)

    assert report["paper_id"] == str(paper_id)
    assert report["total_questions"] == 1
    assert report["modes"] == ["hybrid", "lexical"]
    assert report["per_mode"]["hybrid"]["gold_page_hit_at_k"] == 1
    assert report["per_mode"]["lexical"]["retrieved_non_empty_count"] == 0
