"""Render a combined markdown report for real PaperPilot evaluation outputs."""

from __future__ import annotations

import argparse
from pathlib import Path

from scripts.eval_real_common import load_json_output, render_real_eval_markdown


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--retrieval-report",
        required=True,
        help="Retrieval JSON report path, for example ../eval/results/real_retrieval_report.json.",
    )
    parser.add_argument(
        "--qa-report",
        required=True,
        help="QA JSON report path, for example ../eval/results/real_qa_report.json.",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Markdown output path, for example ../eval/results/real_eval_report.md.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    retrieval_report = load_json_output(Path(args.retrieval_report).resolve())
    qa_report = load_json_output(Path(args.qa_report).resolve())
    output_path = Path(args.output).resolve()

    markdown = render_real_eval_markdown(
        retrieval_report=retrieval_report,
        qa_report=qa_report,
        title="PaperPilot Real Eval Report",
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(markdown, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
