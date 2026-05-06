"""Retrieval and grounding modules for PaperPilot backend."""

from app.rag.chunking import ChunkDraft, PARSER_VERSION, build_page_aware_chunks, detect_section_heading

__all__ = [
    "ChunkDraft",
    "PARSER_VERSION",
    "build_page_aware_chunks",
    "detect_section_heading",
]
