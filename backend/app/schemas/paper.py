"""Pydantic response schemas for paper APIs."""

from datetime import datetime
from enum import StrEnum
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class PaperStatus(StrEnum):
    """Allowed paper processing states."""

    UPLOADED = "uploaded"
    PARSING = "parsing"
    READY = "ready"
    FAILED = "failed"


class PaperResponse(BaseModel):
    """Paper metadata returned by protected APIs."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str | None
    original_filename: str
    stored_filename: str
    storage_path: str
    content_type: str
    file_size_bytes: int
    status: PaperStatus
    error_message: str | None
    embedding_status: str
    embedding_error_message: str | None
    embedding_provider: str | None = None
    embedding_model: str | None = None
    embedded_at: datetime | None
    created_at: datetime
    updated_at: datetime


class PaperListResponse(BaseModel):
    """List response for uploaded papers."""

    papers: list[PaperResponse]


class PaperUploadResponse(BaseModel):
    """Upload response wrapping the created paper record."""

    paper: PaperResponse


class PaperDeleteResponse(BaseModel):
    """Delete response for one uploaded paper."""

    deleted: bool
    paper_id: UUID


class PaperPageResponse(BaseModel):
    """Stored per-page text for a parsed paper."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    paper_id: UUID
    page_number: int
    text: str
    char_count: int
    created_at: datetime


class PaperChunkResponse(BaseModel):
    """Stored page-aware chunk for a parsed paper."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    paper_id: UUID
    page_start: int
    page_end: int
    chunk_index: int
    section: str | None
    text: str
    char_count: int
    token_estimate: int | None
    embedding_model: str | None
    parser_version: str
    created_at: datetime


class PaperPagesResponse(BaseModel):
    """List response for parsed paper pages."""

    pages: list[PaperPageResponse]


class PaperChunksResponse(BaseModel):
    """List response for parsed paper chunks."""

    chunks: list[PaperChunkResponse]


class RetrievalRequest(BaseModel):
    """Request payload for paper chunk retrieval."""

    query: str
    top_k: int | None = Field(default=None, ge=1)
    mode: Literal["hybrid", "vector", "lexical"] = "hybrid"


class RetrievedChunk(BaseModel):
    """Ranked evidence chunk returned by retrieval."""

    chunk_id: UUID
    paper_id: UUID
    citation_id: str | None = None
    chunk_index: int
    page_start: int
    page_end: int
    page_label: str | None = None
    section: str | None
    text: str
    char_count: int
    vector_score: float | None
    lexical_score: float | None
    final_score: float
    rank: int


class RetrievalResponse(BaseModel):
    """Retrieval response containing ranked evidence chunks."""

    paper_id: UUID
    query: str
    mode: Literal["hybrid", "vector", "lexical"]
    top_k: int
    chunks: list[RetrievedChunk]


class QARequest(BaseModel):
    """Request payload for grounded QA over one paper."""

    query: str
    top_k: int | None = Field(default=None, ge=1)
    retrieval_mode: Literal["hybrid", "vector", "lexical"] = "hybrid"


class QACitationPreview(BaseModel):
    """Display-safe citation metadata for one answer source."""

    citation_id: str
    page_start: int
    page_end: int
    page_label: str | None = None
    section: str | None
    quote_preview: str


class QAEvidencePreview(BaseModel):
    """Display-safe evidence excerpt shown in QA history and detail cards."""

    citation_id: str | None = None
    page_start: int
    page_end: int
    page_label: str | None = None
    section: str | None
    text: str


class QAAnswer(BaseModel):
    """Citation-grounded QA response for one paper question."""

    paper_id: UUID
    query: str
    answer: str
    unsupported: bool
    reason_code: str | None = None
    provider: str | None = None
    model: str | None = None
    interaction_id: UUID | None = None
    created_at: datetime | None = None
    citations: list[QACitationPreview]
    evidence_chunks: list[QAEvidencePreview]
    retrieval_mode: Literal["hybrid", "vector", "lexical"]
    top_k: int


class QAHistoryInteraction(BaseModel):
    """Persisted QA interaction shown in the Ask history."""

    id: UUID
    paper_id: UUID
    question: str
    answer: str
    status: Literal["answered", "unsupported", "failed"]
    error_code: str | None = None
    error_message: str | None = None
    citations: list[QACitationPreview]
    evidence: list[QAEvidencePreview]
    created_at: datetime


class QAHistoryResponse(BaseModel):
    """List response for one paper's persisted QA history."""

    interactions: list[QAHistoryInteraction]


class QAHistoryClearResponse(BaseModel):
    """Response for clearing one paper's persisted QA history."""

    deleted: bool
    paper_id: UUID
    deleted_count: int
    message: str
