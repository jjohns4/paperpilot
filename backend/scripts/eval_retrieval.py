"""Lightweight retrieval metrics for local PaperPilot evaluation."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

from pydantic import BaseModel, ValidationError, field_validator

from app.db.session import SessionLocal
from app.schemas.paper import RetrievalRequest, RetrievalResponse
from app.services.retrieval_service import RetrievalService


class RetrievalQuestion(BaseModel):
    """Human-authored retrieval question with gold evidence hints."""

    id: str
    query: str
    gold_pages: list[int]
    gold_chunk_indices: list[int] | None = None
    notes: str | None = None

    @field_validator("id", "query")
    @classmethod
    def validate_non_empty_text(cls, value: str) -> str:
        trimmed = value.strip()
        if not trimmed:
            raise ValueError("Question id and query must not be empty.")
        return trimmed

    @field_validator("gold_pages")
    @classmethod
    def validate_gold_pages(cls, value: list[int]) -> list[int]:
        if not value:
            raise ValueError("gold_pages must contain at least one page number.")
        if any(page <= 0 for page in value):
            raise ValueError("gold_pages must contain positive page numbers.")
        return value

    @field_validator("gold_chunk_indices")
    @classmethod
    def validate_gold_chunk_indices(cls, value: list[int] | None) -> list[int] | None:
        if value is None:
            return None
        if any(chunk_index < 0 for chunk_index in value):
            raise ValueError("gold_chunk_indices must contain non-negative indices.")
        return value


def _round_metric(value: float) -> float:
    return round(value, 6)


def parse_modes(raw_modes: str) -> list[str]:
    """Parse and validate retrieval modes from a comma-separated CLI value."""

    allowed_modes = {"hybrid", "vector", "lexical"}
    modes: list[str] = []
    for raw_mode in raw_modes.split(","):
        mode = raw_mode.strip().lower()
        if not mode:
            continue
        if mode not in allowed_modes:
            raise ValueError(f"Unsupported retrieval mode: {raw_mode}")
        if mode not in modes:
            modes.append(mode)

    if not modes:
        raise ValueError("At least one retrieval mode must be provided.")

    return modes


def load_questions(question_path: Path) -> list[RetrievalQuestion]:
    """Load and validate a retrieval question set from JSON."""

    try:
        payload = json.loads(question_path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"Question file does not exist: {question_path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"Question file is not valid JSON: {question_path}") from exc

    if not isinstance(payload, list):
        raise ValueError("Retrieval question file must contain a JSON array.")
    if not payload:
        raise ValueError("Retrieval question file must contain at least one question.")

    try:
        return [RetrievalQuestion.model_validate(item) for item in payload]
    except ValidationError as exc:
        raise ValueError(f"Invalid retrieval question format: {exc}") from exc


def validate_top_k(top_k: int) -> int:
    """Require a positive retrieval evaluation top-k."""

    if top_k <= 0:
        raise ValueError("top_k must be positive.")
    return top_k


def page_range_hits_gold(page_start: int, page_end: int, gold_pages: list[int]) -> bool:
    """Return whether a retrieved chunk overlaps any gold page."""

    return any(page_start <= gold_page <= page_end for gold_page in gold_pages)


def chunk_index_hits_gold(
    chunk_index: int,
    gold_chunk_indices: list[int] | None,
) -> bool | None:
    """Return whether a chunk index matches the optional gold chunk set."""

    if gold_chunk_indices is None:
        return None
    return chunk_index in gold_chunk_indices


def build_question_result(
    question: RetrievalQuestion,
    mode: str,
    response: RetrievalResponse,
) -> dict[str, object]:
    """Convert a retrieval response into a JSON-friendly per-question result."""

    returned_chunks = [
        {
            "rank": chunk.rank,
            "chunk_index": chunk.chunk_index,
            "page_start": chunk.page_start,
            "page_end": chunk.page_end,
            "section": chunk.section,
            "final_score": chunk.final_score,
            "vector_score": chunk.vector_score,
            "lexical_score": chunk.lexical_score,
            "text_preview": chunk.text[:220],
        }
        for chunk in response.chunks
    ]

    hit_gold_page = any(
        page_range_hits_gold(chunk.page_start, chunk.page_end, question.gold_pages)
        for chunk in response.chunks
    )

    hit_gold_chunk = None
    if question.gold_chunk_indices is not None:
        hit_gold_chunk = any(
            chunk_index_hits_gold(chunk.chunk_index, question.gold_chunk_indices)
            for chunk in response.chunks
        )

    return {
        "id": question.id,
        "query": question.query,
        "gold_pages": question.gold_pages,
        "gold_chunk_indices": question.gold_chunk_indices,
        "mode": mode,
        "hit_gold_page": hit_gold_page,
        "hit_gold_chunk": hit_gold_chunk,
        "returned_chunks": returned_chunks,
    }


def aggregate_mode_results(
    mode: str,
    question_results: list[dict[str, object]],
) -> dict[str, object]:
    """Aggregate retrieval metrics for one mode."""

    total_questions = len(question_results)
    retrieved_non_empty_count = sum(
        1 for result in question_results if result["returned_chunks"]
    )
    gold_page_hit_at_k = sum(
        1 for result in question_results if result["hit_gold_page"] is True
    )
    chunk_recall_results = [
        result["hit_gold_chunk"]
        for result in question_results
        if result["hit_gold_chunk"] is not None
    ]
    top_scores = [
        result["returned_chunks"][0]["final_score"]
        for result in question_results
        if result["returned_chunks"]
    ]
    avg_returned_chunks = (
        _round_metric(
            sum(len(result["returned_chunks"]) for result in question_results) / total_questions
        )
        if total_questions
        else 0.0
    )

    return {
        "mode": mode,
        "retrieved_non_empty_count": retrieved_non_empty_count,
        "retrieved_non_empty_rate": (
            _round_metric(retrieved_non_empty_count / total_questions) if total_questions else 0.0
        ),
        "gold_page_hit_at_k": gold_page_hit_at_k,
        "gold_page_hit_rate_at_k": (
            _round_metric(gold_page_hit_at_k / total_questions) if total_questions else 0.0
        ),
        "chunk_recall_at_k": (
            _round_metric(sum(1 for hit in chunk_recall_results if hit) / len(chunk_recall_results))
            if chunk_recall_results
            else None
        ),
        "chunk_recall_question_count": len(chunk_recall_results),
        "avg_returned_chunks": avg_returned_chunks,
        "avg_top_final_score": (
            _round_metric(sum(top_scores) / len(top_scores)) if top_scores else 0.0
        ),
        "questions": question_results,
    }


def evaluate_mode(
    service: RetrievalService,
    paper_id: UUID,
    questions: list[RetrievalQuestion],
    mode: str,
    top_k: int,
) -> dict[str, object]:
    """Run retrieval for every question in one mode and aggregate the results."""

    question_results: list[dict[str, object]] = []
    for question in questions:
        response = service.search(
            paper_id,
            RetrievalRequest(query=question.query, top_k=top_k, mode=mode),
        )
        question_results.append(build_question_result(question, mode, response))

    return aggregate_mode_results(mode, question_results)


def build_report(
    service: RetrievalService,
    paper_id: UUID,
    questions: list[RetrievalQuestion],
    modes: list[str],
    top_k: int,
) -> dict[str, object]:
    """Build a retrieval evaluation report for one paper."""

    return {
        "paper_id": str(paper_id),
        "top_k": top_k,
        "modes": modes,
        "total_questions": len(questions),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "per_mode": {
            mode: evaluate_mode(service, paper_id, questions, mode, top_k)
            for mode in modes
        },
    }


def parse_args() -> argparse.Namespace:
    """Parse CLI arguments for local retrieval evaluation."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paper-id", required=True, help="Paper UUID to evaluate.")
    parser.add_argument(
        "--questions",
        required=True,
        help="Question set JSON path, for example ../eval/retrieval_questions.json.",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Output JSON path, for example ../eval/results/retrieval_metrics.json.",
    )
    parser.add_argument(
        "--modes",
        default="hybrid,vector,lexical",
        help="Comma-separated retrieval modes.",
    )
    parser.add_argument(
        "--top-k",
        type=int,
        default=5,
        help="Top-k retrieval depth for each mode.",
    )
    return parser.parse_args()


def main() -> int:
    """Run retrieval evaluation and write a JSON report."""

    args = parse_args()
    paper_id = UUID(args.paper_id)
    question_path = Path(args.questions).resolve()
    output_path = Path(args.output).resolve()
    questions = load_questions(question_path)
    modes = parse_modes(args.modes)
    top_k = validate_top_k(args.top_k)

    session = SessionLocal()
    try:
        service = RetrievalService(session=session, settings=service_settings())
        report = build_report(service, paper_id, questions, modes, top_k)
    finally:
        session.close()

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return 0


def service_settings():
    """Resolve cached app settings for retrieval evaluation."""

    from app.core.config import get_settings

    return get_settings()


if __name__ == "__main__":
    raise SystemExit(main())
