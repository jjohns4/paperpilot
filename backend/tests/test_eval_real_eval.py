"""Tests for real evaluation helpers and report generation."""

from __future__ import annotations

import json
from pathlib import Path
from uuid import UUID, uuid4

import pytest

from app.schemas.paper import QAAnswer, QACitationPreview, QAEvidencePreview, RetrievedChunk, RetrievalResponse
from app.services.qa_service import QAServiceError
from scripts.eval_real_common import (
    RealEvalQuestion,
    RealEvalQuestionSet,
    aggregate_qa_summary,
    aggregate_retrieval_summary,
    build_qa_question_result,
    build_retrieval_question_result,
    load_real_question_set,
    render_real_eval_markdown,
    resolve_paper_id,
)
from scripts.eval_real_qa import build_real_qa_report
from scripts.eval_real_retrieval import build_real_retrieval_report


class _FakeRetrievalService:
    def __init__(self, responses: dict[str, RetrievalResponse]) -> None:
        self.responses = responses
        self.calls: list[tuple[UUID, str, int, str]] = []

    def search(self, paper_id: UUID, request) -> RetrievalResponse:
        self.calls.append((paper_id, request.query, request.top_k, request.mode))
        return self.responses[request.query]


class _FakeQAService:
    def __init__(self, responses: dict[str, QAAnswer | Exception]) -> None:
        self.responses = responses
        self.calls: list[tuple[UUID, str, int, str]] = []

    def ask_question(self, paper_id: UUID, request) -> QAAnswer:
        self.calls.append((paper_id, request.query, request.top_k, request.retrieval_mode))
        response = self.responses[request.query]
        if isinstance(response, Exception):
            raise response
        return response


def _retrieval_chunk(
    *,
    rank: int,
    chunk_index: int,
    page_start: int,
    page_end: int,
    final_score: float,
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
        vector_score=None,
        lexical_score=None,
        final_score=final_score,
        rank=rank,
    )


def _retrieval_response(
    *,
    query: str,
    chunks: list[RetrievedChunk],
) -> RetrievalResponse:
    return RetrievalResponse(
        paper_id=uuid4(),
        query=query,
        mode="hybrid",
        top_k=5,
        chunks=chunks,
    )


def _qa_answer(
    paper_id: UUID,
    *,
    unsupported: bool = False,
) -> QAAnswer:
    return QAAnswer(
        paper_id=paper_id,
        query="这篇论文的核心创新是什么？",
        answer="论文提出了一个新的方法模块。[1]",
        unsupported=unsupported,
        reason_code="retrieval_no_evidence" if unsupported else None,
        provider="dashscope",
        model="qwen-plus",
        interaction_id=uuid4(),
        created_at=None,
        citations=[] if unsupported else [
            QACitationPreview(
                citation_id="[1]",
                page_start=3,
                page_end=3,
                page_label="第 3 页",
                section="Method",
                quote_preview="The paper proposes a new module.",
            )
        ],
        evidence_chunks=[] if unsupported else [
            QAEvidencePreview(
                citation_id="[1]",
                page_start=3,
                page_end=3,
                page_label="第 3 页",
                section="Method",
                text="The paper proposes a new module.",
            )
        ],
        retrieval_mode="hybrid",
        top_k=5,
    )


def test_load_real_question_set_reads_alias_object(tmp_path: Path) -> None:
    question_path = tmp_path / "real_questions.json"
    paper_id = uuid4()
    question_path.write_text(
        json.dumps(
            {
                "paper_aliases": {"paper_a": str(paper_id)},
                "questions": [
                    {
                        "id": "q1",
                        "paper_alias": "paper_a",
                        "question": "这篇论文的方法是什么？",
                        "question_type": "method",
                        "gold_pages": [3, 4],
                        "gold_answer_points": ["方法主体在第 3-4 页展开。"],
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    question_set = load_real_question_set(question_path)

    assert question_set.paper_aliases["paper_a"] == paper_id
    assert question_set.questions[0].gold_pages == [3, 4]
    assert question_set.questions[0].question_type == "method"


def test_load_real_question_set_rejects_empty_question_set(tmp_path: Path) -> None:
    question_path = tmp_path / "real_questions.json"
    question_path.write_text(json.dumps({"questions": []}), encoding="utf-8")

    with pytest.raises(ValueError) as exc_info:
        load_real_question_set(question_path)

    assert "at least one question" in str(exc_info.value)


def test_load_real_question_set_rejects_missing_gold_pages(tmp_path: Path) -> None:
    question_path = tmp_path / "real_questions.json"
    question_path.write_text(
        json.dumps(
            {
                "questions": [
                    {
                        "id": "q1",
                        "paper_id": str(uuid4()),
                        "question": "缺少 gold pages",
                        "question_type": "method",
                        "gold_pages": [],
                    }
                ]
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError) as exc_info:
        load_real_question_set(question_path)

    assert "gold_pages" in str(exc_info.value)


def test_load_real_question_set_rejects_non_positive_gold_pages(tmp_path: Path) -> None:
    question_path = tmp_path / "real_questions.json"
    question_path.write_text(
        json.dumps(
            {
                "questions": [
                    {
                        "id": "q1",
                        "paper_id": str(uuid4()),
                        "question": "包含非法页码",
                        "question_type": "method",
                        "gold_pages": [0, 3],
                    }
                ]
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError) as exc_info:
        load_real_question_set(question_path)

    assert "gold_pages" in str(exc_info.value)


def test_retrieval_metric_aggregation_computes_expected_values() -> None:
    question = RealEvalQuestion(
        id="q1",
        paper_id=uuid4(),
        question="方法是什么？",
        question_type="method",
        gold_pages=[1, 2],
        gold_answer_points=["方法在第 1-2 页"],
    )
    response = _retrieval_response(
        query=question.question,
        chunks=[
            _retrieval_chunk(rank=1, chunk_index=0, page_start=1, page_end=1, final_score=0.9),
            _retrieval_chunk(rank=2, chunk_index=1, page_start=3, page_end=3, final_score=0.8),
        ],
    )
    result = build_retrieval_question_result(
        question,
        question.paper_id,
        response,
        evaluation_top_k=5,
    )

    summary = aggregate_retrieval_summary([result], retrieval_mode="hybrid", evaluation_top_k=5)

    assert result["gold_page_hit_at_3"] is True
    assert result["gold_page_hit_at_5"] is True
    assert result["recall_at_3"] == 0.5
    assert summary["recall_at_3"] == 0.5
    assert summary["gold_page_hit_at_5"] == 1.0


def test_real_retrieval_report_aggregates_per_question_metrics() -> None:
    paper_id = uuid4()
    question_set = RealEvalQuestionSet(
        paper_aliases={"paper_a": paper_id},
        questions=[
            RealEvalQuestion(
                id="q1",
                paper_alias="paper_a",
                question="方法是什么？",
                question_type="method",
                gold_pages=[1],
                gold_answer_points=["方法在第 1 页"],
            )
        ],
    )
    retrieval_service = _FakeRetrievalService(
        {
            "方法是什么？": _retrieval_response(
                query="方法是什么？",
                chunks=[
                    _retrieval_chunk(rank=1, chunk_index=0, page_start=1, page_end=1, final_score=0.9),
                ],
            )
        }
    )

    report = build_real_retrieval_report(
        service=retrieval_service,
        question_set=question_set,
        retrieval_mode="hybrid",
        top_k=5,
    )

    assert report["paper_count"] == 1
    assert report["question_count"] == 1
    assert report["metrics"]["recall_at_3"] == 1.0
    assert "embedding" not in json.dumps(report, ensure_ascii=False).lower()


def test_qa_metric_aggregation_marks_manual_review_required() -> None:
    paper_id = uuid4()
    question = RealEvalQuestion(
        id="q1",
        paper_id=paper_id,
        question="这篇论文的核心创新是什么？",
        question_type="contribution",
        gold_pages=[3],
        gold_answer_points=["核心创新位于第 3 页"],
    )
    answer = _qa_answer(paper_id)
    result = build_qa_question_result(
        question,
        paper_id,
        answer,
        top_k=5,
        retrieval_mode="hybrid",
    )
    summary = aggregate_qa_summary([result])

    assert result["manual_review_required"] is True
    assert result["has_citation"] is True
    assert result["citation_page_hit"] is True
    assert summary["manual_review_required_count"] == 1
    assert summary["citation_page_hit_count"] == 1


def test_real_qa_report_keeps_failed_cases_structured() -> None:
    paper_id = uuid4()
    question_set = RealEvalQuestionSet(
        questions=[
            RealEvalQuestion(
                id="q1",
                paper_id=paper_id,
                question="这篇论文的核心创新是什么？",
                question_type="contribution",
                gold_pages=[3],
                gold_answer_points=["核心创新位于第 3 页"],
            ),
            RealEvalQuestion(
                id="q2",
                paper_id=paper_id,
                question="这篇论文的实验结果如何？",
                question_type="experiment",
                gold_pages=[5],
                gold_answer_points=["实验结果位于第 5 页"],
            ),
        ],
    )
    qa_service = _FakeQAService(
        {
            "这篇论文的核心创新是什么？": _qa_answer(paper_id),
            "这篇论文的实验结果如何？": QAServiceError("provider_failed", "provider failed", 503),
        }
    )

    report = build_real_qa_report(
        service=qa_service,
        question_set=question_set,
        retrieval_mode="hybrid",
        top_k=5,
    )

    assert report["paper_count"] == 1
    assert report["metrics"]["failed_count"] == 1
    assert report["metrics"]["manual_review_required_count"] == 1
    assert report["per_question_results"][1]["status"] == "failed"
    assert "correctness" not in json.dumps(report, ensure_ascii=False).lower()


def test_real_eval_markdown_report_contains_manual_review_disclaimer() -> None:
    retrieval_report = {
        "paper_count": 1,
        "question_count": 1,
        "metrics": {
            "recall_at_3": 1.0,
            "recall_at_5": 1.0,
            "gold_page_hit_at_3": 1.0,
            "gold_page_hit_at_5": 1.0,
            "retrieved_non_empty_rate": 1.0,
        },
        "per_question_results": [
            {
                "question_id": "q1",
                "paper_id": str(uuid4()),
                "paper_alias": "paper_a",
                "question_type": "method",
                "gold_page_hit_at_3": True,
                "gold_page_hit_at_5": True,
                "recall_at_3": 1.0,
                "recall_at_5": 1.0,
            }
        ],
    }
    qa_report = {
        "paper_count": 1,
        "question_count": 1,
        "metrics": {
            "has_citation_rate": 1.0,
            "citation_page_hit_rate": 1.0,
            "unsupported_rate": 0.0,
            "failed_rate": 0.0,
            "manual_review_required_rate": 1.0,
        },
        "per_question_results": [
            {
                "question_id": "q1",
                "paper_id": str(uuid4()),
                "paper_alias": "paper_a",
                "status": "answered",
                "has_citation": True,
                "citation_page_hit": True,
                "manual_review_required": True,
                "unsupported_answer_detected": False,
            }
        ],
    }

    markdown = render_real_eval_markdown(
        retrieval_report=retrieval_report,
        qa_report=qa_report,
    )

    assert "PaperPilot Real Eval Report" in markdown
    assert "answered_count" in markdown
    assert "unsupported_count" in markdown
    assert "failed_count" in markdown
    assert "manual_review_required" in markdown
    assert "embedding" not in markdown.lower()
