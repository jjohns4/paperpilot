"""Helpers for presenting retrieved evidence as readable product excerpts."""

from __future__ import annotations

import re

_BOUNDARY_NOISE_LINE_PATTERN = re.compile(r"^(?:page\s+\d+|\d+|[-_=]{3,})$", re.IGNORECASE)
_SENTENCE_BREAK_CHARS = ".!?;:。！？；："


def clean_section_label(section: str | None) -> str | None:
    """Return a user-facing section label or ``None`` when it is not meaningful."""

    cleaned = re.sub(r"\s+", " ", (section or "")).strip()
    if not cleaned:
        return None

    if cleaned.lower() in {"unknown", "none", "null", "n/a"}:
        return None

    return cleaned


def normalize_evidence_text(text: str) -> str:
    """Collapse whitespace and strip obvious boundary noise conservatively."""

    raw_lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    normalized_lines: list[str] = []
    for raw_line in raw_lines:
        cleaned_line = re.sub(r"\s+", " ", raw_line).strip()
        if cleaned_line:
            normalized_lines.append(cleaned_line)

    while normalized_lines and _BOUNDARY_NOISE_LINE_PATTERN.fullmatch(normalized_lines[0]):
        normalized_lines.pop(0)
    while normalized_lines and _BOUNDARY_NOISE_LINE_PATTERN.fullmatch(normalized_lines[-1]):
        normalized_lines.pop()

    return re.sub(r"\s+", " ", " ".join(normalized_lines)).strip()


def format_page_label(page_start: int, page_end: int) -> str:
    """Format one- or multi-page evidence locations for Chinese product UI."""

    if page_start == page_end:
        return f"第 {page_start} 页"
    return f"第 {page_start}-{page_end} 页"


def _needs_leading_ellipsis(text: str) -> bool:
    if not text:
        return False

    first_char = text[0]
    return first_char.islower() or first_char in ",;:)]}，；：、）】」》"


def build_evidence_excerpt(text: str, *, max_chars: int = 380) -> str:
    """Build a readable excerpt without changing the source wording."""

    normalized = normalize_evidence_text(text)
    if not normalized:
        return ""

    prefix = "……" if _needs_leading_ellipsis(normalized) else ""
    if len(normalized) <= max_chars:
        return f"{prefix}{normalized}" if prefix else normalized

    search_start = max(0, max_chars - 80)
    cut_index = max_chars
    for index in range(search_start, min(len(normalized), max_chars)):
        if normalized[index] in _SENTENCE_BREAK_CHARS:
            cut_index = index + 1

    excerpt = normalized[:cut_index].rstrip(" ,;:，；：")
    if prefix:
        excerpt = f"{prefix}{excerpt}"
    return f"{excerpt}……"
