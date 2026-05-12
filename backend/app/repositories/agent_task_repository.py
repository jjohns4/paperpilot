"""Repository helpers for persisted agent tasks."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.agent_task import AgentTask


class AgentTaskRepository:
    """Database access for bounded agent task persistence."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def create(
        self,
        paper_id: UUID,
        task_type: str,
        user_instruction: str | None = None,
        input_json: dict[str, Any] | None = None,
    ) -> AgentTask:
        """Create a new agent task record."""

        record = AgentTask(
            id=uuid4(),
            paper_id=paper_id,
            task_type=task_type,
            status="queued",
            user_instruction=user_instruction,
            input_json=input_json,
        )
        self.session.add(record)
        try:
            self.session.commit()
        except Exception:
            self.session.rollback()
            raise
        self.session.refresh(record)
        return record

    def get_by_id(self, task_id: UUID) -> AgentTask | None:
        """Return an agent task by primary key."""

        statement = select(AgentTask).where(AgentTask.id == task_id)
        return self.session.scalar(statement)

    def list_by_paper_id(self, paper_id: UUID) -> list[AgentTask]:
        """Return all agent tasks for one paper, newest first."""

        statement = (
            select(AgentTask)
            .where(AgentTask.paper_id == paper_id)
            .order_by(AgentTask.created_at.desc())
        )
        return list(self.session.scalars(statement))

    def update_status(
        self,
        task_id: UUID,
        status: str,
        *,
        steps_json: dict[str, Any] | list | None = None,
        result_markdown: str | None = None,
        citations_json: list | None = None,
        provider: str | None = None,
        model: str | None = None,
        error_message: str | None = None,
        completed_at: datetime | None = None,
    ) -> AgentTask:
        """Update task status and optional result fields."""

        record = self.get_by_id(task_id)
        if record is None:
            raise ValueError(f"Agent task {task_id} not found.")

        record.status = status
        if steps_json is not None:
            record.steps_json = steps_json
        if result_markdown is not None:
            record.result_markdown = result_markdown
        if citations_json is not None:
            record.citations_json = citations_json
        if provider is not None:
            record.provider = provider
        if model is not None:
            record.model = model
        if error_message is not None:
            record.error_message = error_message
        if completed_at is not None:
            record.completed_at = completed_at

        self.session.add(record)
        try:
            self.session.commit()
        except Exception:
            self.session.rollback()
            raise
        self.session.refresh(record)
        return record

    def delete_by_paper_id(self, paper_id: UUID) -> None:
        """Stage deletion of all agent tasks for one paper."""

        self.session.execute(delete(AgentTask).where(AgentTask.paper_id == paper_id))
