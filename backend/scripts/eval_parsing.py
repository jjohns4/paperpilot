"""Lightweight parsing and chunking metrics for local PaperPilot evaluation."""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from time import perf_counter

from app.parsers.pdf_parser import PDFParserError, parse_pdf
from app.rag.chunking import build_page_aware_chunks


@dataclass(frozen=True, slots=True)
class PerFileMetrics:
    """Evaluation metrics for a single PDF file."""

    filename: str
    success: bool
    error_message: str | None
    page_count: int
    char_count: int
    empty_page_count: int
    chunk_count: int
    avg_chunk_chars: float
    section_detected_chunk_count: int
    parse_seconds: float
    covered_chunk_count: int


def _iter_pdf_paths(input_dir: Path) -> list[Path]:
    return sorted(
        path for path in input_dir.rglob("*") if path.is_file() and path.suffix.lower() == ".pdf"
    )


def _round_metric(value: float) -> float:
    return round(value, 6)


def evaluate_pdf(pdf_path: Path) -> PerFileMetrics:
    """Parse and chunk one PDF, recording lightweight metrics."""

    start = perf_counter()
    try:
        parsed = parse_pdf(pdf_path)
        chunks = build_page_aware_chunks(parsed.pages)
    except (PDFParserError, Exception) as exc:
        elapsed = perf_counter() - start
        return PerFileMetrics(
            filename=pdf_path.name,
            success=False,
            error_message=str(exc),
            page_count=0,
            char_count=0,
            empty_page_count=0,
            chunk_count=0,
            avg_chunk_chars=0.0,
            section_detected_chunk_count=0,
            parse_seconds=_round_metric(elapsed),
            covered_chunk_count=0,
        )

    elapsed = perf_counter() - start
    page_count = parsed.page_count
    char_count = sum(page.char_count for page in parsed.pages)
    empty_page_count = sum(1 for page in parsed.pages if page.char_count == 0)
    chunk_count = len(chunks)
    total_chunk_chars = sum(chunk.char_count for chunk in chunks)
    section_detected_chunk_count = sum(1 for chunk in chunks if chunk.section is not None)
    covered_chunk_count = sum(
        1
        for chunk in chunks
        if 1 <= chunk.page_start <= chunk.page_end <= max(page_count, 0)
    )

    return PerFileMetrics(
        filename=pdf_path.name,
        success=True,
        error_message=None,
        page_count=page_count,
        char_count=char_count,
        empty_page_count=empty_page_count,
        chunk_count=chunk_count,
        avg_chunk_chars=_round_metric(total_chunk_chars / chunk_count) if chunk_count else 0.0,
        section_detected_chunk_count=section_detected_chunk_count,
        parse_seconds=_round_metric(elapsed),
        covered_chunk_count=covered_chunk_count,
    )


def build_summary(per_file_metrics: list[PerFileMetrics]) -> dict[str, object]:
    """Aggregate per-file parsing metrics into a small JSON-friendly summary."""

    total_pdfs = len(per_file_metrics)
    successful_files = [item for item in per_file_metrics if item.success]
    parsed_successfully = len(successful_files)
    parse_failed = total_pdfs - parsed_successfully
    total_pages = sum(item.page_count for item in successful_files)
    total_chars = sum(item.char_count for item in successful_files)
    empty_page_count = sum(item.empty_page_count for item in successful_files)
    total_chunks = sum(item.chunk_count for item in successful_files)
    total_chunk_chars = sum(item.avg_chunk_chars * item.chunk_count for item in successful_files)
    covered_chunk_count = sum(item.covered_chunk_count for item in successful_files)
    section_detected_chunk_count = sum(
        item.section_detected_chunk_count for item in successful_files
    )

    return {
        "total_pdfs": total_pdfs,
        "parsed_successfully": parsed_successfully,
        "parse_failed": parse_failed,
        "parse_success_rate": _round_metric(parsed_successfully / total_pdfs) if total_pdfs else 0.0,
        "avg_parse_seconds": (
            _round_metric(
                sum(item.parse_seconds for item in successful_files) / parsed_successfully
            )
            if parsed_successfully
            else 0.0
        ),
        "total_pages": total_pages,
        "total_chars": total_chars,
        "avg_chars_per_pdf": (
            _round_metric(total_chars / parsed_successfully) if parsed_successfully else 0.0
        ),
        "empty_page_count": empty_page_count,
        "empty_page_rate": _round_metric(empty_page_count / total_pages) if total_pages else 0.0,
        "total_chunks": total_chunks,
        "avg_chunks_per_pdf": (
            _round_metric(total_chunks / parsed_successfully) if parsed_successfully else 0.0
        ),
        "avg_chunk_chars": (
            _round_metric(total_chunk_chars / total_chunks) if total_chunks else 0.0
        ),
        "chunk_page_range_coverage_rate": (
            _round_metric(covered_chunk_count / total_chunks) if total_chunks else 0.0
        ),
        "section_detected_chunk_count": section_detected_chunk_count,
        "section_detected_chunk_rate": (
            _round_metric(section_detected_chunk_count / total_chunks) if total_chunks else 0.0
        ),
        "per_file": [asdict(item) for item in per_file_metrics],
    }


def evaluate_directory(input_dir: Path) -> dict[str, object]:
    """Evaluate every PDF in a directory tree."""

    pdf_paths = _iter_pdf_paths(input_dir)
    per_file_metrics = [evaluate_pdf(path) for path in pdf_paths]
    return build_summary(per_file_metrics)


def parse_args() -> argparse.Namespace:
    """Parse CLI arguments for the lightweight evaluation script."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", required=True, help="Directory containing PDF files.")
    parser.add_argument(
        "--output",
        required=True,
        help="Output JSON path, for example eval/results/parsing_metrics.json.",
    )
    return parser.parse_args()


def main() -> int:
    """Run parsing metrics collection and write a JSON report."""

    args = parse_args()
    input_dir = Path(args.input_dir).resolve()
    output_path = Path(args.output).resolve()

    if not input_dir.exists() or not input_dir.is_dir():
        raise SystemExit(f"Input directory does not exist: {input_dir}")

    metrics = evaluate_directory(input_dir)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
