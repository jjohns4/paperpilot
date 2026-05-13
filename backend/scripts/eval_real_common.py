"""Shared helpers for real PaperPilot evaluation scripts."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

from app.schemas.paper import QAAnswer, RetrievedChunk, RetrievalResponse

REAL_QUESTION_TYPES = (
    "method",
    "contribution",
    "experiment",
    "limitation",
    "dataset",
    "metric",
    "background",
    "cross_section",
)


class RealEvalQuestion(BaseModel):
    """One human-authored real evaluation question."""

    id: str
    paper_id: UUID | None = None
    paper_alias: str | None = None
    question: str
    question_type: Literal[
        "method",
        "contribution",
        "experiment",
        "limitation",
        "dataset",
        "metric",
        "background",
        "cross_section",
    ]
    gold_pages: list[int]
    gold_answer_points: list[str] = Field(default_factory=list)
    notes: str | None = None

    @field_validator("id", "question", "paper_alias", "notes")
    @classmethod
    def _normalize_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        trimmed = value.strip()
        if value is not None and not trimmed:
            raise ValueError("Text fields must not be empty.")
        return trimmed

    @field_validator("gold_pages")
    @classmethod
    def _validate_gold_pages(cls, value: list[int]) -> list[int]:
        if not value:
            raise ValueError("gold_pages must contain at least one page number.")
        if any(page <= 0 for page in value):
            raise ValueError("gold_pages must contain positive page numbers.")
        return sorted(set(value))

    @field_validator("gold_answer_points")
    @classmethod
    def _normalize_answer_points(cls, value: list[str]) -> list[str]:
        points = [item.strip() for item in value if item.strip()]
        return points

    @model_validator(mode="after")
    def _validate_paper_reference(self) -> "RealEvalQuestion":
        if self.paper_id is None and self.paper_alias is None:
            raise ValueError("Each question must define paper_id or paper_alias.")
        return self


class RealEvalQuestionSet(BaseModel):
    """Real evaluation question set with optional alias mapping."""

    model_config = ConfigDict(extra="forbid")

    paper_aliases: dict[str, UUID] = Field(default_factory=dict)
    questions: list[RealEvalQuestion]

    @field_validator("paper_aliases")
    @classmethod
    def _normalize_aliases(cls, value: dict[str, UUID]) -> dict[str, UUID]:
        normalized: dict[str, UUID] = {}
        for alias, paper_id in value.items():
            trimmed_alias = alias.strip()
            if not trimmed_alias:
                raise ValueError("paper_aliases must not contain empty aliases.")
            normalized[trimmed_alias] = paper_id
        return normalized

    @model_validator(mode="after")
    def _validate_non_empty_questions(self) -> "RealEvalQuestionSet":
        if not self.questions:
            raise ValueError("Real evaluation question file must contain at least one question.")
        question_ids = [question.id for question in self.questions]
        if len(question_ids) != len(set(question_ids)):
            raise ValueError("Real evaluation question ids must be unique.")
        return self


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def default_eval_dir() -> Path:
    return repo_root() / "eval"


def load_real_question_set(question_path: Path) -> RealEvalQuestionSet:
    """Load and validate a real evaluation question set."""

    try:
        payload = json.loads(question_path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"Question file does not exist: {question_path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"Question file is not valid JSON: {question_path}") from exc

    if isinstance(payload, list):
        payload = {"questions": payload}
    if not isinstance(payload, dict):
        raise ValueError("Real evaluation question file must contain a JSON object or array.")

    try:
        return RealEvalQuestionSet.model_validate(payload)
    except ValidationError as exc:
        raise ValueError(f"Invalid real evaluation question format: {exc}") from exc


def resolve_paper_id(question: RealEvalQuestion, paper_aliases: dict[str, UUID]) -> UUID:
    """Resolve the paper UUID for one question."""

    if question.paper_id is not None:
        return question.paper_id
    assert question.paper_alias is not None
    try:
        return paper_aliases[question.paper_alias]
    except KeyError as exc:
        raise ValueError(
            f"Unknown paper_alias '{question.paper_alias}' for question '{question.id}'.",
        ) from exc


def round_metric(value: float) -> float:
    return round(value, 6)


def normalize_text(text: str) -> str:
    return " ".join(text.split())


def gold_pages_hit(
    chunks: list[RetrievedChunk],
    gold_pages: list[int],
) -> tuple[list[int], float]:
    """Return the gold pages hit by a chunk set and the question-level recall."""

    covered_pages: set[int] = set()
    for chunk in chunks:
        for page in gold_pages:
            if chunk.page_start <= page <= chunk.page_end:
                covered_pages.add(page)
    sorted_pages = sorted(covered_pages)
    recall = round_metric(len(sorted_pages) / len(gold_pages)) if gold_pages else 0.0
    return sorted_pages, recall


def summarize_chunk(chunk: RetrievedChunk) -> dict[str, object]:
    """Return a report-safe chunk summary without raw embeddings."""

    return {
        "rank": chunk.rank,
        "chunk_index": chunk.chunk_index,
        "page_start": chunk.page_start,
        "page_end": chunk.page_end,
        "section": chunk.section,
        "page_label": chunk.page_label,
        "final_score": chunk.final_score,
        "text_preview": normalize_text(chunk.text)[:220],
    }


def build_retrieval_question_result(
    question: RealEvalQuestion,
    paper_id: UUID,
    response: RetrievalResponse,
    *,
    evaluation_top_k: int,
) -> dict[str, object]:
    """Build a report-safe retrieval result for one question."""

    chunks = list(response.chunks)
    chunk_summary = [summarize_chunk(chunk) for chunk in chunks]

    metrics: dict[str, object] = {}
    for k in (3, 5):
        subset = chunks[:k]
        hit_pages, recall = gold_pages_hit(subset, question.gold_pages)
        metrics[f"gold_pages_hit_at_{k}"] = hit_pages
        metrics[f"gold_page_hit_at_{k}"] = bool(hit_pages)
        metrics[f"recall_at_{k}"] = recall

    return {
        "question_id": question.id,
        "paper_id": str(paper_id),
        "paper_alias": question.paper_alias,
        "question": question.question,
        "question_type": question.question_type,
        "notes": question.notes,
        "gold_pages": question.gold_pages,
        "gold_answer_points": question.gold_answer_points,
        "retrieval_mode": response.mode,
        "requested_top_k": evaluation_top_k,
        "returned_chunk_count": len(chunks),
        "returned_chunks": chunk_summary,
        **metrics,
    }


def aggregate_retrieval_summary(
    question_results: list[dict[str, object]],
    *,
    retrieval_mode: str,
    evaluation_top_k: int,
) -> dict[str, object]:
    """Aggregate retrieval metrics across all questions."""

    total_questions = len(question_results)
    paper_ids = {
        str(result["paper_id"])
        for result in question_results
    }
    retrieved_non_empty_count = sum(
        1 for result in question_results if int(result["returned_chunk_count"]) > 0
    )
    recall_at_3_values = [float(result["recall_at_3"]) for result in question_results]
    recall_at_5_values = [float(result["recall_at_5"]) for result in question_results]
    hit_at_3_values = [1.0 if result["gold_page_hit_at_3"] else 0.0 for result in question_results]
    hit_at_5_values = [1.0 if result["gold_page_hit_at_5"] else 0.0 for result in question_results]
    avg_returned_chunks = (
        round_metric(
            sum(int(result["returned_chunk_count"]) for result in question_results) / total_questions,
        )
        if total_questions
        else 0.0
    )

    return {
        "retrieval_mode": retrieval_mode,
        "evaluation_top_k": evaluation_top_k,
        "paper_count": len(paper_ids),
        "question_count": total_questions,
        "retrieved_non_empty_count": retrieved_non_empty_count,
        "retrieved_non_empty_rate": (
            round_metric(retrieved_non_empty_count / total_questions) if total_questions else 0.0
        ),
        "recall_at_3": round_metric(sum(recall_at_3_values) / total_questions) if total_questions else 0.0,
        "recall_at_5": round_metric(sum(recall_at_5_values) / total_questions) if total_questions else 0.0,
        "gold_page_hit_at_3": round_metric(sum(hit_at_3_values) / total_questions) if total_questions else 0.0,
        "gold_page_hit_at_5": round_metric(sum(hit_at_5_values) / total_questions) if total_questions else 0.0,
        "avg_returned_chunks": avg_returned_chunks,
    }


def build_qa_question_result(
    question: RealEvalQuestion,
    paper_id: UUID,
    answer: QAAnswer,
    *,
    top_k: int,
    retrieval_mode: str,
) -> dict[str, object]:
    """Build a report-safe QA result for one question."""

    cited_pages = sorted(
        {
            citation.page_start
            for citation in answer.citations
            if citation.page_start is not None
        }
    )
    gold_pages_hit = sorted(set(cited_pages).intersection(question.gold_pages))
    citation_page_hit = bool(gold_pages_hit)

    unsupported_answer_detected = bool(answer.unsupported or answer.reason_code)
    manual_review_required = not answer.unsupported

    return {
        "question_id": question.id,
        "paper_id": str(paper_id),
        "paper_alias": question.paper_alias,
        "question": question.question,
        "question_type": question.question_type,
        "notes": question.notes,
        "gold_pages": question.gold_pages,
        "gold_answer_points": question.gold_answer_points,
        "answer": answer.answer,
        "answer_length": len(answer.answer),
        "citations": [
            {
                "citation_id": citation.citation_id,
                "page_start": citation.page_start,
                "page_end": citation.page_end,
                "page_label": citation.page_label,
                "section": citation.section,
                "quote_preview": citation.quote_preview,
            }
            for citation in answer.citations
        ],
        "cited_pages": cited_pages,
        "has_citation": bool(answer.citations),
        "citation_page_hit": citation_page_hit,
        "gold_pages_hit": gold_pages_hit,
        "unsupported_answer_detected": unsupported_answer_detected,
        "manual_review_required": manual_review_required,
        "status": "unsupported" if answer.unsupported else "answered",
        "reason_code": answer.reason_code,
        "retrieval_mode": retrieval_mode,
        "top_k": top_k,
    }


def aggregate_qa_summary(question_results: list[dict[str, object]]) -> dict[str, object]:
    """Aggregate QA evaluation metrics across all questions."""

    total_questions = len(question_results)
    paper_ids = {
        str(result["paper_id"])
        for result in question_results
    }
    answered_count = sum(1 for result in question_results if result["status"] == "answered")
    unsupported_count = sum(1 for result in question_results if result["status"] == "unsupported")
    failed_count = sum(1 for result in question_results if result["status"] == "failed")
    has_citation_count = sum(1 for result in question_results if result["has_citation"])
    citation_page_hit_count = sum(1 for result in question_results if result["citation_page_hit"])
    manual_review_required_count = sum(
        1 for result in question_results if result["manual_review_required"]
    )

    return {
        "paper_count": len(paper_ids),
        "question_count": total_questions,
        "answered_count": answered_count,
        "unsupported_count": unsupported_count,
        "failed_count": failed_count,
        "has_citation_count": has_citation_count,
        "citation_page_hit_count": citation_page_hit_count,
        "manual_review_required_count": manual_review_required_count,
        "has_citation_rate": (
            round_metric(has_citation_count / total_questions) if total_questions else 0.0
        ),
        "citation_page_hit_rate": (
            round_metric(citation_page_hit_count / total_questions) if total_questions else 0.0
        ),
        "unsupported_rate": (
            round_metric(unsupported_count / total_questions) if total_questions else 0.0
        ),
        "failed_rate": round_metric(failed_count / total_questions) if total_questions else 0.0,
        "manual_review_required_rate": (
            round_metric(manual_review_required_count / total_questions) if total_questions else 0.0
        ),
    }


def load_json_output(path: Path) -> dict[str, object]:
    """Load a generated eval JSON payload."""

    return json.loads(path.read_text(encoding="utf-8"))


def write_json_output(path: Path, payload: dict[str, object]) -> None:
    """Write a JSON eval payload with a trailing newline."""

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _markdown_table(headers: list[str], rows: list[list[str]]) -> str:
    widths = [len(header) for header in headers]
    for row in rows:
        for index, cell in enumerate(row):
            widths[index] = max(widths[index], len(cell))

    def format_row(row: list[str]) -> str:
        cells = [cell.ljust(widths[index]) for index, cell in enumerate(row)]
        return "| " + " | ".join(cells) + " |"

    separator = "| " + " | ".join("-" * width for width in widths) + " |"
    lines = [format_row(headers), separator]
    lines.extend(format_row(row) for row in rows)
    return "\n".join(lines)


def render_real_eval_markdown(
    *,
    retrieval_report: dict[str, object] | None = None,
    qa_report: dict[str, object] | None = None,
    title: str = "PaperPilot Real Eval Report",
) -> str:
    """Render a markdown summary for real evaluation reports."""

    lines: list[str] = [f"# {title}", ""]
    lines.append(
        "这份报告来自真实论文、真实问题集和真实模型输出。"
        "其中 retrieval 指标和 citation page hit 指标为自动统计，"
        "QA 正确性仍需要人工复查，不应写成自动准确率。"
    )
    lines.append("")

    if retrieval_report is not None:
        metrics = retrieval_report["metrics"] if "metrics" in retrieval_report else retrieval_report
        lines.extend(
            [
                "## Retrieval",
                "",
                f"- 论文数：{retrieval_report['paper_count']}",
                f"- 问题数：{retrieval_report['question_count']}",
                f"- 自动统计的 `recall@3`：{metrics['recall_at_3']}",
                f"- 自动统计的 `recall@5`：{metrics['recall_at_5']}",
                f"- 自动统计的 `gold_page_hit@3`：{metrics['gold_page_hit_at_3']}",
                f"- 自动统计的 `gold_page_hit@5`：{metrics['gold_page_hit_at_5']}",
                f"- `retrieved_non_empty_rate`：{metrics['retrieved_non_empty_rate']}",
                "",
            ]
        )
        retrieval_rows = []
        for result in retrieval_report["per_question_results"]:
            retrieval_rows.append(
                [
                    str(result["question_id"]),
                    str(result.get("paper_alias") or result["paper_id"]),
                    str(result["question_type"]),
                    str(result["gold_page_hit_at_3"]),
                    str(result["gold_page_hit_at_5"]),
                    str(result["recall_at_3"]),
                    str(result["recall_at_5"]),
                ]
            )
        if retrieval_rows:
            lines.append(
                _markdown_table(
                    [
                        "Question",
                        "Paper",
                        "Type",
                        "Hit@3",
                        "Hit@5",
                        "Recall@3",
                        "Recall@5",
                    ],
                    retrieval_rows,
                )
            )
            lines.append("")

    if qa_report is not None:
        metrics = qa_report["metrics"] if "metrics" in qa_report else qa_report
        lines.extend(
            [
                "## QA",
                "",
                f"- 论文数：{qa_report['paper_count']}",
                f"- 问题数：{qa_report['question_count']}",
                f"- `answered_count`：{metrics.get('answered_count', 0)}",
                f"- `unsupported_count`：{metrics.get('unsupported_count', 0)}",
                f"- `failed_count`：{metrics.get('failed_count', 0)}",
                f"- `manual_review_required_count`：{metrics.get('manual_review_required_count', 0)}",
                f"- `has_citation_rate`：{metrics['has_citation_rate']}",
                f"- `citation_page_hit_rate`：{metrics['citation_page_hit_rate']}",
                f"- `unsupported_rate`：{metrics['unsupported_rate']}",
                f"- `failed_rate`：{metrics['failed_rate']}",
                f"- `manual_review_required_rate`：{metrics['manual_review_required_rate']}",
                "",
                "### 说明",
                "",
                "- `has_citation` 和 `citation_page_hit` 为自动统计。",
                "- `manual_review_required` 表示该 QA 结果不能自动判定正确性。",
                "- 不要把这里的分数写成 LLM judge 或最终准确率。",
                "",
            ]
        )
        qa_rows = []
        for result in qa_report["per_question_results"]:
            qa_rows.append(
                [
                    str(result["question_id"]),
                    str(result.get("paper_alias") or result["paper_id"]),
                    str(result["status"]),
                    str(result["has_citation"]),
                    str(result["citation_page_hit"]),
                    str(result["manual_review_required"]),
                    str(result["unsupported_answer_detected"]),
                ]
            )
        if qa_rows:
            lines.append(
                _markdown_table(
                    [
                        "Question",
                        "Paper",
                        "Status",
                        "Has citation",
                        "Citation hit",
                        "Manual review",
                        "Unsupported",
                    ],
                    qa_rows,
                )
            )
            lines.append("")

    return "\n".join(lines).strip() + "\n"
