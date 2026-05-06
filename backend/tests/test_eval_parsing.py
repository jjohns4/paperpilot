"""Tests for lightweight parsing evaluation metrics."""

import json
from pathlib import Path

import fitz

from scripts.eval_parsing import evaluate_directory, main


def _write_pdf(pdf_path: Path, page_texts: list[str]) -> None:
    document = fitz.open()
    for text in page_texts:
        page = document.new_page()
        if text:
            page.insert_text((72, 72), text)
    document.save(pdf_path)
    document.close()


def test_evaluate_directory_collects_metrics_for_tiny_pdf(tmp_path) -> None:
    input_dir = tmp_path / "sample_papers"
    input_dir.mkdir()
    _write_pdf(
        input_dir / "paper.pdf",
        ["Abstract\nTiny evaluation test.", "1 Introduction\nMore text here."],
    )

    metrics = evaluate_directory(input_dir)

    assert metrics["total_pdfs"] == 1
    assert metrics["parsed_successfully"] == 1
    assert metrics["parse_failed"] == 0
    assert metrics["total_pages"] == 2
    assert metrics["total_chunks"] >= 1
    assert metrics["chunk_page_range_coverage_rate"] == 1.0
    assert metrics["section_detected_chunk_count"] >= 1
    assert metrics["per_file"][0]["filename"] == "paper.pdf"
    assert metrics["per_file"][0]["success"] is True


def test_evaluate_directory_records_failed_parse_without_crashing(tmp_path) -> None:
    input_dir = tmp_path / "sample_papers"
    input_dir.mkdir()
    _write_pdf(input_dir / "good.pdf", ["Abstract\nGood paper."])
    (input_dir / "broken.pdf").write_bytes(b"not a real pdf")

    metrics = evaluate_directory(input_dir)

    assert metrics["total_pdfs"] == 2
    assert metrics["parsed_successfully"] == 1
    assert metrics["parse_failed"] == 1
    failed = next(item for item in metrics["per_file"] if item["filename"] == "broken.pdf")
    assert failed["success"] is False
    assert failed["error_message"]


def test_main_writes_json_output(tmp_path, monkeypatch) -> None:
    input_dir = tmp_path / "sample_papers"
    input_dir.mkdir()
    _write_pdf(input_dir / "paper.pdf", ["Abstract\nCLI output test."])
    output_path = tmp_path / "results" / "parsing_metrics.json"

    monkeypatch.setattr(
        "sys.argv",
        [
            "eval_parsing.py",
            "--input-dir",
            str(input_dir),
            "--output",
            str(output_path),
        ],
    )

    assert main() == 0
    payload = json.loads(output_path.read_text(encoding="utf-8"))
    assert payload["total_pdfs"] == 1
