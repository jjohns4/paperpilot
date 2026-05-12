"""Unit tests for readable evidence display helpers."""

from app.rag.evidence_display import build_evidence_excerpt, format_page_label, normalize_evidence_text


def test_normalize_evidence_text_collapses_newlines_and_spaces() -> None:
    raw_text = "Page 3\n\nThis   is a\nretrieved   passage.\n\n4"

    normalized = normalize_evidence_text(raw_text)

    assert normalized == "This is a retrieved passage."


def test_build_evidence_excerpt_stays_within_reasonable_length() -> None:
    raw_text = "This is a long evidence sentence. " * 40

    excerpt = build_evidence_excerpt(raw_text, max_chars=120)

    assert len(excerpt) <= 122
    assert excerpt.endswith("……")


def test_format_page_label_supports_cross_page_ranges() -> None:
    assert format_page_label(3, 3) == "第 3 页"
    assert format_page_label(3, 4) == "第 3-4 页"
