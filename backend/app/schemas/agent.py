"""API schemas for bounded agent tasks."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class CreateAgentTaskRequest(BaseModel):
    """Request body for creating an agent task."""

    task_type: str = Field(max_length=64)
    user_instruction: str | None = Field(default=None, max_length=2000)


class AgentTaskResponse(BaseModel):
    """Public response for one agent task."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    paper_id: UUID
    task_type: str
    status: str
    user_instruction: str | None = None
    result_markdown: str | None = None
    citations_json: list | None = None
    provider: str | None = None
    model: str | None = None
    error_message: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    completed_at: datetime | None = None


class AgentTaskListResponse(BaseModel):
    """Response for listing agent tasks."""

    tasks: list[AgentTaskResponse]
