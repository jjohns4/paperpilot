"""Unit tests for page-aware chunking."""

from app.parsers.pdf_parser import ParsedPage
from app.rag.chunking import build_page_aware_chunks
from app.rag.paper_structure import (
    ABSTRACT_SECTION,
    EXPERIMENTS_SECTION,
    FRONT_MATTER_SECTION,
    INTRODUCTION_SECTION,
    METHOD_SECTION,
    REFERENCES_SECTION,
)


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
    assert any(chunk.section == "Experiments" for chunk in chunks)


def test_chunking_labels_front_matter_abstract_method_experiments_and_references() -> None:
    pages = [
        ParsedPage(
            page_number=1,
            text=(
                "IEEE TRANSACTIONS ON PATTERN ANALYSIS AND MACHINE INTELLIGENCE, VOL. 46, 2024\n"
                "11532\n"
                "A Paper Title\n"
                "Alice Smith, Bob Lee\n"
                "This work was supported by Grant 123456.\n"
                "Abstract—We propose a satellite video detection framework.\n"
                "It addresses a long-standing challenge in moving object detection."
            ),
            char_count=280,
        ),
        ParsedPage(
            page_number=2,
            text=(
                "1 Introduction\n\n"
                "Moving object detection remains challenging because targets are tiny.\n\n"
                "III. Methodology\n\n"
                "Our framework contains a motion branch and a fusion module."
            ),
            char_count=176,
        ),
        ParsedPage(
            page_number=3,
            text=(
                "IV. Experiments\n\n"
                "Experimental results report precision, recall, F1, and ablation gains.\n\n"
                "References\n\n"
                "[1] Prior work."
            ),
            char_count=136,
        ),
    ]

    chunks = build_page_aware_chunks(pages)
    sections = [chunk.section for chunk in chunks]

    assert FRONT_MATTER_SECTION in sections
    assert ABSTRACT_SECTION in sections
    assert INTRODUCTION_SECTION in sections
    assert METHOD_SECTION in sections
    assert EXPERIMENTS_SECTION in sections
    assert REFERENCES_SECTION in sections
    assert any("Abstract" in chunk.text for chunk in chunks if chunk.section == ABSTRACT_SECTION)
