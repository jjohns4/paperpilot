"""Deterministic page-aware chunking for parsed paper text."""

import math
import re
from dataclasses import dataclass
from typing import Final

from app.parsers.pdf_parser import ParsedPage
from app.rag.paper_structure import (
    ABSTRACT_SECTION,
    FRONT_MATTER_SECTION,
    REFERENCES_SECTION,
    canonicalize_section_label,
    infer_semantic_section,
    normalized_heading_token,
)

PARSER_VERSION: Final[str] = "pymupdf-text-v2"
TARGET_CHARS: Final[int] = 2400
OVERLAP_CHARS: Final[int] = 300
MAX_BLOCK_CHARS: Final[int] = 2800

_SECTION_ALIASES: Final[dict[str, str]] = {
    "abstract": "Abstract",
    "introduction": "Introduction",
    "related work": "Related Work",
    "background": "Related Work",
    "method": "Method",
    "methods": "Method",
    "methodology": "Methodology",
    "approach": "Method",
    "experiments": "Experiments",
    "experimental setup": "Experiments",
    "results": "Results",
    "discussion": "Discussion",
    "conclusion": "Conclusion",
    "conclusions": "Conclusion",
    "future work": "Limitations",
    "limitations": "Limitations",
    "evaluation": "Experiments",
    "ablation": "Experiments",
    "implementation details": "Method",
    "acknowledgments": "Acknowledgments",
    "acknowledgements": "Acknowledgments",
    "references": "References",
}
_PAGE_NUMBER_LINE_PATTERN = re.compile(r"^\d{1,6}$")
_JOURNAL_HEADER_PATTERN = re.compile(
    r"^(?:ieee|acm).*(?:vol\.|transactions|letters|journal|conference)",
    re.IGNORECASE,
)
_RUNNING_HEADER_PATTERN = re.compile(r"^[A-Z][A-Z\s.,&-]+et al\.:", re.IGNORECASE)
_ABSTRACT_SPLIT_PATTERN = re.compile(r"(?i)\babstract\s*[—:-]")
_INLINE_HEADING_PATTERN = re.compile(
    r"(?im)^(?:[ivxlcdm]+|\d+)(?:\.\d+)*[\.\s]+([a-z][^\n]{1,80})$"
)


@dataclass(frozen=True, slots=True)
class ChunkDraft:
    """Chunk payload ready for database persistence."""

    page_start: int
    page_end: int
    chunk_index: int
    section: str | None
    text: str
    char_count: int
    token_estimate: int | None
    embedding_model: str | None
    parser_version: str


@dataclass(frozen=True, slots=True)
class _Block:
    page_number: int
    text: str
    section: str | None


def _normalize_heading(text: str) -> str:
    return normalized_heading_token(text)


def detect_section_heading(text: str) -> str | None:
    """Detect common academic paper section headings."""

    candidate_lines = [line.strip() for line in text.splitlines() if line.strip()]
    for line in candidate_lines[:6]:
        normalized = _normalize_heading(line)
        if normalized in _SECTION_ALIASES:
            return _SECTION_ALIASES[normalized]
        match = _INLINE_HEADING_PATTERN.match(line)
        if match:
            normalized_match = _normalize_heading(match.group(1))
            if normalized_match in _SECTION_ALIASES:
                return _SECTION_ALIASES[normalized_match]
    return None


def _is_heading_only_block(text: str, heading: str | None) -> bool:
    if heading is None:
        return False
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if len(lines) != 1:
        return False
    return _normalize_heading(lines[0]) in _SECTION_ALIASES


def _normalize_source_text(text: str) -> str:
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    normalized = re.sub(r"(\w)-\n(?=\w)", r"\1", normalized)
    return normalized


def _clean_block_text(text: str) -> str:
    cleaned_lines: list[str] = []
    for raw_line in text.splitlines():
        line = re.sub(r"\s+", " ", raw_line).strip()
        if not line:
            continue
        if _PAGE_NUMBER_LINE_PATTERN.fullmatch(line):
            continue
        if _JOURNAL_HEADER_PATTERN.match(line):
            continue
        if _RUNNING_HEADER_PATTERN.match(line):
            continue
        cleaned_lines.append(line)
    return "\n".join(cleaned_lines).strip()


def _split_abstract_block(text: str) -> list[tuple[str, str | None]]:
    match = _ABSTRACT_SPLIT_PATTERN.search(text)
    if match is None or match.start() == 0:
        return [(text, None)]

    prefix = text[: match.start()].strip()
    abstract = text[match.start() :].strip()
    parts: list[tuple[str, str | None]] = []
    if prefix:
        parts.append((prefix, FRONT_MATTER_SECTION))
    if abstract:
        parts.append((abstract, ABSTRACT_SECTION))
    return parts or [(text, None)]


def _iter_blocks(pages: list[ParsedPage]) -> list[_Block]:
    blocks: list[_Block] = []
    current_section: str | None = None

    for page in pages:
        page_text = _normalize_source_text(page.text).strip()
        if not page_text:
            continue

        raw_blocks = [segment.strip() for segment in re.split(r"\n\s*\n", page_text) if segment.strip()]
        if not raw_blocks:
            raw_blocks = [page_text]

        for raw_block in raw_blocks:
            cleaned_block = _clean_block_text(raw_block)
            if not cleaned_block:
                continue
            split_blocks = _split_abstract_block(cleaned_block)
            for split_block, forced_section in split_blocks:
                heading = canonicalize_section_label(forced_section) or detect_section_heading(
                    split_block
                )
                if heading is not None:
                    current_section = heading
                semantic_section = infer_semantic_section(
                    split_block,
                    section=heading or current_section,
                    page_number=page.page_number,
                )
                if semantic_section is not None:
                    current_section = semantic_section
                if _is_heading_only_block(split_block, semantic_section):
                    continue
                blocks.append(
                    _Block(
                        page_number=page.page_number,
                        text=split_block,
                        section=semantic_section or current_section,
                    )
                )

    return blocks


def _split_large_block(block: _Block) -> list[_Block]:
    if len(block.text) <= MAX_BLOCK_CHARS:
        return [block]

    parts: list[_Block] = []
    start = 0
    while start < len(block.text):
        end = min(len(block.text), start + MAX_BLOCK_CHARS)
        if end < len(block.text):
            split_at = block.text.rfind(" ", start, end)
            if split_at > start + (MAX_BLOCK_CHARS // 2):
                end = split_at
        piece = block.text[start:end].strip()
        if piece:
            parts.append(_Block(page_number=block.page_number, text=piece, section=block.section))
        if end >= len(block.text):
            break
        start = max(0, end - OVERLAP_CHARS)
    return parts


def _estimate_tokens(text: str) -> int:
    return max(1, math.ceil(len(text) / 4))


def _overlap_entries(blocks: list[_Block]) -> list[_Block]:
    overlap: list[_Block] = []
    char_total = 0
    for block in reversed(blocks):
        overlap.insert(0, block)
        char_total += len(block.text)
        if char_total >= OVERLAP_CHARS:
            break
    return overlap


def _current_section(blocks: list[_Block]) -> str | None:
    for block in reversed(blocks):
        if block.section:
            return block.section
    return None


def build_page_aware_chunks(pages: list[ParsedPage]) -> list[ChunkDraft]:
    """Create deterministic chunks that preserve paper page boundaries."""

    source_blocks: list[_Block] = []
    for block in _iter_blocks(pages):
        source_blocks.extend(_split_large_block(block))

    if not source_blocks:
        return []

    chunks: list[ChunkDraft] = []
    current_blocks: list[_Block] = []
    current_length = 0
    has_fresh_content = False

    def flush_current() -> None:
        nonlocal current_blocks, current_length, has_fresh_content
        if not current_blocks or not has_fresh_content:
            return

        chunk_text = "\n\n".join(block.text for block in current_blocks).strip()
        if not chunk_text:
            return

        section = _current_section(current_blocks)
        chunks.append(
            ChunkDraft(
                page_start=current_blocks[0].page_number,
                page_end=current_blocks[-1].page_number,
                chunk_index=len(chunks),
                section=section,
                text=chunk_text,
                char_count=len(chunk_text),
                token_estimate=_estimate_tokens(chunk_text),
                embedding_model=None,
                parser_version=PARSER_VERSION,
            )
        )
        current_blocks = _overlap_entries(current_blocks)
        current_length = sum(len(block.text) for block in current_blocks)
        has_fresh_content = False

    for block in source_blocks:
        if current_blocks and block.section and block.section != _current_section(current_blocks):
            flush_current()
        candidate_length = current_length + len(block.text) + (2 if current_blocks else 0)
        if current_blocks and candidate_length > TARGET_CHARS:
            flush_current()

        current_blocks.append(block)
        current_length += len(block.text) + (2 if len(current_blocks) > 1 else 0)
        has_fresh_content = True

    flush_current()
    return chunks
