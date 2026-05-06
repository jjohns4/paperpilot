"""Unit tests for the PyMuPDF parser."""

import fitz

from app.parsers.pdf_parser import parse_pdf


def test_parse_pdf_extracts_page_text(tmp_path) -> None:
    pdf_path = tmp_path / "tiny.pdf"
    document = fitz.open()
    page = document.new_page()
    page.insert_text((72, 72), "Abstract\nTiny parser test.")
    document.save(pdf_path)
    document.close()

    parsed = parse_pdf(pdf_path)

    assert parsed.page_count == 1
    assert len(parsed.pages) == 1
    assert parsed.pages[0].page_number == 1
    assert "Tiny parser test." in parsed.pages[0].text
