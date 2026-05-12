"""Pydantic schemas for per-paper reading notes."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class NoteResponse(BaseModel):
    """Persisted reading note for one paper."""

    model_config = ConfigDict(from_attributes=True)

    paper_id: UUID
    content_markdown: str
    created_at: datetime | None = None
    updated_at: datetime | None = None


class NoteUpdateRequest(BaseModel):
    """Request body for creating or replacing a paper note."""

    content_markdown: str = Field(max_length=200_000)


class NoteAppendRequest(BaseModel):
    """Request body for appending content to a paper note."""

    title: str | None = Field(default=None, max_length=500)
    content_markdown: str = Field(max_length=200_000)
