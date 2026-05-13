"""Real retrieval evaluation over human-authored question sets."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path

from app.db.session import SessionLocal
from app.schemas.paper import RetrievalRequest
from app.services.retrieval_service import RetrievalService
from scripts.eval_real_common import (
    aggregate_retrieval_summary,
    build_retrieval_question_result,
    load_real_question_set,
    resolve_paper_id,
    write_json_output,
)


def build_real_retrieval_report(
    *,
    service: RetrievalService,
    question_set,
    retrieval_mode: str,
    top_k: int,
) -> dict[str, object]:
    """Run retrieval on all real evaluation questions and build a JSON report."""

    evaluation_top_k = max(top_k, 5)
    per_question_results: list[dict[str, object]] = []
    for question in question_set.questions:
        paper_id = resolve_paper_id(question, question_set.paper_aliases)
        response = service.search(
            paper_id,
            RetrievalRequest(query=question.question, top_k=evaluation_top_k, mode=retrieval_mode),
        )
        per_question_results.append(
            build_retrieval_question_result(
                question,
                paper_id,
                response,
                evaluation_top_k=evaluation_top_k,
            )
        )

    summary = aggregate_retrieval_summary(
        per_question_results,
        retrieval_mode=retrieval_mode,
        evaluation_top_k=evaluation_top_k,
    )
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "paper_count": summary["paper_count"],
        "question_count": summary["question_count"],
        "requested_top_k": top_k,
        "evaluation_top_k": evaluation_top_k,
        "retrieval_mode": retrieval_mode,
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
        help="Output JSON path, for example ../eval/results/real_retrieval_report.json.",
    )
    parser.add_argument(
        "--retrieval-mode",
        default="hybrid",
        choices=("hybrid", "vector", "lexical"),
        help="Retrieval mode for the eval run.",
    )
    parser.add_argument(
        "--top-k",
        type=int,
        default=5,
        help="Requested retrieval depth; the eval always computes recall@3 and recall@5.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    question_path = Path(args.questions).resolve()
    output_path = Path(args.output).resolve()
    question_set = load_real_question_set(question_path)

    session = SessionLocal()
    try:
        service = RetrievalService(session=session, settings=service_settings())
        report = build_real_retrieval_report(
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
