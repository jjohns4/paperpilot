"""Pydantic schemas for bounded Paper Map generation and retrieval."""

from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class PaperMapCitation(BaseModel):
    """Citation metadata used by the Paper Map."""

    citation_id: str
    chunk_id: UUID
    chunk_index: int
    page_start: int
    page_end: int
    section: str | None
    quote_preview: str


class PaperMapSectionItem(BaseModel):
    """One structured Paper Map statement with citations."""

    text: str
    citation_ids: list[str] = Field(default_factory=list)


class PaperMapSection(BaseModel):
    """One Paper Map section with summary, items, and citations."""

    title: str
    summary: str
    items: list[PaperMapSectionItem] = Field(default_factory=list)
    citation_ids: list[str] = Field(default_factory=list)


class PaperMapRetrievalTraceItem(BaseModel):
    """Retrieval trace item for one task/chunk pair used during map generation."""

    task_name: str
    query: str
    chunk_id: UUID
    chunk_index: int
    page_start: int
    page_end: int
    section: str | None
    rank: int
    selected_for_map: bool
    citation_id: str | None
    selection_reason: str | None = None
    rejection_reason: str | None = None
    final_score: float
    vector_score: float | None
    lexical_score: float | None


class PaperMapResponse(BaseModel):
    """Stored or newly generated structured Paper Map."""

    paper_id: UUID
    status: Literal["generated", "failed"]
    provider: str | None = None
    model: str | None = None
    one_sentence_summary: PaperMapSection
    research_problem: PaperMapSection
    contributions: PaperMapSection
    method_pipeline: PaperMapSection
    experiments: PaperMapSection
    limitations: PaperMapSection
    suggested_reading_path: PaperMapSection
    key_terms: list[PaperMapSectionItem]
    citations: list[PaperMapCitation]
    retrieval_trace: list[PaperMapRetrievalTraceItem]
    failure_reason_code: str | None = None
    error_message: str | None = None
    generated_at: datetime | None
