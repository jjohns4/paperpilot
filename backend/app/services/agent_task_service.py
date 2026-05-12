"""API orchestration service for bounded agent tasks."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.repositories.agent_task_repository import AgentTaskRepository
from app.repositories.paper_repository import PaperRepository
from app.schemas.agent import (
    AgentTaskListResponse,
    AgentTaskResponse,
    CreateAgentTaskRequest,
)
from app.workers.queue import enqueue_agent_task

SUPPORTED_TASK_TYPES = {"reading_brief"}


class AgentTaskServiceError(ValueError):
    """Structured service error for agent task operations."""

    def __init__(self, code: str, message: str, status_code: int) -> None:
        super().__init__(message)
        self.code = code
        self.status_code = status_code


class AgentTaskService:
    """Create, list, and retrieve bounded agent tasks for one paper."""

    def __init__(
        self,
        session: Session,
        settings: Settings,
        *,
        paper_repository: PaperRepository | None = None,
        agent_task_repository: AgentTaskRepository | None = None,
        enqueue_fn: object | None = None,
    ) -> None:
        self.session = session
        self.settings = settings
        self.paper_repository = paper_repository or PaperRepository(session)
        self.agent_task_repository = agent_task_repository or AgentTaskRepository(session)
        self._enqueue_fn = enqueue_fn or enqueue_agent_task

    def _ensure_paper_exists(self, paper_id: UUID) -> object:
        paper = self.paper_repository.get_paper(paper_id)
        if paper is None:
            raise AgentTaskServiceError(
                "paper_not_found",
                f"Paper {paper_id} was not found.",
                404,
            )
        return paper

    def create_task(
        self,
        paper_id: UUID,
        request: CreateAgentTaskRequest,
    ) -> AgentTaskResponse:
        """Validate, create, and enqueue a new agent task."""

        paper = self._ensure_paper_exists(paper_id)

        if getattr(paper, "status", None) != "ready":
            raise AgentTaskServiceError(
                "paper_not_ready_for_agent",
                "论文尚未完成解析，无法创建 Agent 任务。",
                409,
            )

        if getattr(paper, "embedding_status", None) != "ready":
            raise AgentTaskServiceError(
                "paper_embedding_not_ready",
                "AI 检索尚未准备完成，无法创建 Agent 任务。",
                409,
            )

        if request.task_type not in SUPPORTED_TASK_TYPES:
            raise AgentTaskServiceError(
                "unsupported_agent_task_type",
                f"不支持的任务类型：{request.task_type}",
                400,
            )

        record = self.agent_task_repository.create(
            paper_id=paper_id,
            task_type=request.task_type,
            user_instruction=request.user_instruction,
        )

        try:
            self._enqueue_fn(record.id)
        except Exception:
            self.agent_task_repository.update_status(
                record.id,
                "failed",
                error_message="agent_queue_unavailable: 后台任务队列不可用，请稍后重试。",
            )
            record = self.agent_task_repository.get_by_id(record.id)

        return AgentTaskResponse.model_validate(record)

    def list_tasks(self, paper_id: UUID) -> AgentTaskListResponse:
        """Return all agent tasks for one paper."""

        self._ensure_paper_exists(paper_id)
        records = self.agent_task_repository.list_by_paper_id(paper_id)
        return AgentTaskListResponse(
            tasks=[AgentTaskResponse.model_validate(r) for r in records],
        )

    def get_task(self, paper_id: UUID, task_id: UUID) -> AgentTaskResponse:
        """Return one agent task, verifying it belongs to the given paper."""

        self._ensure_paper_exists(paper_id)
        record = self.agent_task_repository.get_by_id(task_id)
        if record is None or record.paper_id != paper_id:
            raise AgentTaskServiceError(
                "agent_task_not_found",
                f"Agent task {task_id} was not found for paper {paper_id}.",
                404,
            )
        return AgentTaskResponse.model_validate(record)
