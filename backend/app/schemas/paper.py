"""Pydantic response schemas for paper APIs."""

from datetime import datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict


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
    embedded_at: datetime | None
    created_at: datetime
    updated_at: datetime


class PaperListResponse(BaseModel):
    """List response for uploaded papers."""

    papers: list[PaperResponse]


class PaperUploadResponse(BaseModel):
    """Upload response wrapping the created paper record."""

    paper: PaperResponse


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
