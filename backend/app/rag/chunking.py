"""Deterministic page-aware chunking for parsed paper text."""

import math
import re
from dataclasses import dataclass
from typing import Final

from app.parsers.pdf_parser import ParsedPage

PARSER_VERSION: Final[str] = "pymupdf-text-v1"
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
    "references": "References",
}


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
    normalized = text.strip().lower().rstrip(":")
    normalized = re.sub(r"^\d+(?:\.\d+)*\s+", "", normalized)
    normalized = re.sub(r"\s+", " ", normalized)
    return normalized


def detect_section_heading(text: str) -> str | None:
    """Detect common academic paper section headings."""

    candidate_lines = [line.strip() for line in text.splitlines() if line.strip()]
    for line in candidate_lines[:3]:
        normalized = _normalize_heading(line)
        if normalized in _SECTION_ALIASES:
            return _SECTION_ALIASES[normalized]
    return None


def _is_heading_only_block(text: str, heading: str | None) -> bool:
    if heading is None:
        return False
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if len(lines) != 1:
        return False
    return _normalize_heading(lines[0]) in _SECTION_ALIASES


def _iter_blocks(pages: list[ParsedPage]) -> list[_Block]:
    blocks: list[_Block] = []
    current_section: str | None = None

    for page in pages:
        page_text = page.text.replace("\r\n", "\n").strip()
        if not page_text:
            continue

        raw_blocks = [segment.strip() for segment in re.split(r"\n\s*\n", page_text) if segment.strip()]
        if not raw_blocks:
            raw_blocks = [page_text]

        for raw_block in raw_blocks:
            heading = detect_section_heading(raw_block)
            if heading is not None:
                current_section = heading
            if _is_heading_only_block(raw_block, heading):
                continue
            blocks.append(
                _Block(
                    page_number=page.page_number,
                    text=raw_block,
                    section=current_section,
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
