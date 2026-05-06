"""Unit tests for page-aware chunking."""

from app.parsers.pdf_parser import ParsedPage
from app.rag.chunking import build_page_aware_chunks


def test_chunking_preserves_page_ranges() -> None:
    pages = [
        ParsedPage(page_number=1, text="Abstract\n\n" + ("A" * 1800), char_count=1809),
        ParsedPage(page_number=2, text="Introduction\n\n" + ("B" * 1800), char_count=1813),
    ]

    chunks = build_page_aware_chunks(pages)

    assert chunks
    assert chunks[0].page_start == 1
    assert chunks[0].page_end == 1
    assert any(chunk.page_start <= 2 <= chunk.page_end for chunk in chunks)


def test_chunking_is_deterministic() -> None:
    pages = [
        ParsedPage(
            page_number=1,
            text="Abstract\n\nDeterministic chunking should return the same slices every time.",
            char_count=77,
        ),
        ParsedPage(
            page_number=2,
            text="Method\n\nWe preserve page ranges and overlap consistently.",
            char_count=58,
        ),
    ]

    first = build_page_aware_chunks(pages)
    second = build_page_aware_chunks(pages)

    assert first == second


def test_chunking_detects_common_section_headings() -> None:
    pages = [
        ParsedPage(
            page_number=1,
            text="1 Introduction\n\nThis paper introduces the parsing pipeline.",
            char_count=63,
        ),
        ParsedPage(
            page_number=2,
            text="Results\n\nThe results section stays detectable in later chunks.",
            char_count=63,
        ),
    ]

    chunks = build_page_aware_chunks(pages)

    assert chunks[0].section == "Introduction"
    assert any(chunk.section == "Results" for chunk in chunks)
