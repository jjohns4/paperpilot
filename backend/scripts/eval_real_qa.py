"""Real QA evaluation over human-authored question sets."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path

from app.db.session import SessionLocal
from app.schemas.paper import QARequest
from app.services.qa_service import QAService, QAServiceError
from scripts.eval_real_common import (
    aggregate_qa_summary,
    build_qa_question_result,
    load_real_question_set,
    resolve_paper_id,
    write_json_output,
)


def build_real_qa_report(
    *,
    service: QAService,
    question_set,
    retrieval_mode: str,
    top_k: int,
) -> dict[str, object]:
    """Run QA on all real evaluation questions and build a JSON report."""

    per_question_results: list[dict[str, object]] = []
    for question in question_set.questions:
        paper_id = resolve_paper_id(question, question_set.paper_aliases)
        try:
            answer = service.ask_question(
                paper_id,
                QARequest(query=question.question, top_k=top_k, retrieval_mode=retrieval_mode),
            )
            result = build_qa_question_result(
                question,
                paper_id,
                answer,
                top_k=top_k,
                retrieval_mode=retrieval_mode,
            )
        except QAServiceError as exc:
            result = {
                "question_id": question.id,
                "paper_id": str(paper_id),
                "paper_alias": question.paper_alias,
                "question": question.question,
                "question_type": question.question_type,
                "notes": question.notes,
                "gold_pages": question.gold_pages,
                "gold_answer_points": question.gold_answer_points,
                "answer": "",
                "answer_length": 0,
                "citations": [],
                "cited_pages": [],
                "has_citation": False,
                "citation_page_hit": False,
                "gold_pages_hit": [],
                "unsupported_answer_detected": False,
                "manual_review_required": False,
                "status": "failed",
                "reason_code": exc.code,
                "error_message": str(exc),
                "retrieval_mode": retrieval_mode,
                "top_k": top_k,
            }
        per_question_results.append(result)

    summary = aggregate_qa_summary(per_question_results)
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "paper_count": summary["paper_count"],
        "question_count": summary["question_count"],
        "retrieval_mode": retrieval_mode,
        "top_k": top_k,
        "metrics": summary,
        "per_question_results": per_question_results,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--questions",
        required=True,
        help="Real question JSON path, for example ../eval/real_questions.json.",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Output JSON path, for example ../eval/results/real_qa_report.json.",
    )
    parser.add_argument(
        "--retrieval-mode",
        default="hybrid",
        choices=("hybrid", "vector", "lexical"),
        help="Retrieval mode for the QA eval run.",
    )
    parser.add_argument(
        "--top-k",
        type=int,
        default=5,
        help="QA retrieval depth.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    question_path = Path(args.questions).resolve()
    output_path = Path(args.output).resolve()
    question_set = load_real_question_set(question_path)

    session = SessionLocal()
    try:
        service = QAService(session=session, settings=service_settings())
        report = build_real_qa_report(
            service=service,
            question_set=question_set,
            retrieval_mode=args.retrieval_mode,
            top_k=args.top_k,
        )
    finally:
        session.close()

    write_json_output(output_path, report)
    return 0


def service_settings():
    from app.core.config import get_settings

    return get_settings()


if __name__ == "__main__":
    raise SystemExit(main())
