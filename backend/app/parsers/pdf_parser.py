"""PyMuPDF-based parser for extracting per-page paper text."""

from dataclasses import dataclass
from pathlib import Path

import fitz


@dataclass(frozen=True, slots=True)
class ParsedPage:
    """Text extracted from a single PDF page."""

    page_number: int
    text: str
    char_count: int


@dataclass(frozen=True, slots=True)
class ParsedDocument:
    """Structured parser output for a single PDF file."""

    page_count: int
    pages: list[ParsedPage]


class PDFParserError(RuntimeError):
    """Raised when a PDF cannot be parsed into structured text."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def parse_pdf(storage_path: str | Path) -> ParsedDocument:
    """Extract per-page text from a stored PDF using PyMuPDF."""

    pdf_path = Path(storage_path)
    if not pdf_path.exists():
        raise PDFParserError(
            "pdf_not_found",
            f"Stored PDF was not found at {pdf_path}.",
        )

    try:
        document = fitz.open(pdf_path)
    except (fitz.EmptyFileError, fitz.FileDataError, RuntimeError, ValueError) as exc:
        raise PDFParserError(
            "unreadable_pdf",
            "The uploaded PDF could not be opened for text extraction.",
        ) from exc

    try:
        if document.needs_pass:
            raise PDFParserError(
                "encrypted_pdf",
                "Encrypted PDFs are not supported for parsing.",
            )

        pages: list[ParsedPage] = []
        for page_index in range(document.page_count):
            page = document.load_page(page_index)
            text = page.get_text("text") or ""
            pages.append(
                ParsedPage(
                    page_number=page_index + 1,
                    text=text,
                    char_count=len(text),
                )
            )

        return ParsedDocument(page_count=document.page_count, pages=pages)
    finally:
        document.close()
