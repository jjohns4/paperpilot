"""Unit tests for agent task service and reading agent execution."""

from datetime import datetime, timezone
from types import SimpleNamespace
from typing import Any
from uuid import UUID, uuid4

import pytest

from app.providers.agent_provider import (
    AgentProviderConfigurationError,
    AgentProviderError,
    AgentProviderResult,
)
from app.rag.agent_prompting import (
    AgentEvidenceBlock,
    AgentSectionBundle,
)
from app.schemas.agent import CreateAgentTaskRequest
from app.schemas.paper import RetrievedChunk, RetrievalResponse
from app.services.agent_task_service import AgentTaskService, AgentTaskServiceError
from app.services.reading_agent_service import ReadingAgentService


# ---------------------------------------------------------------------------
# Fakes
# ---------------------------------------------------------------------------

class _FakePaperRepository:
    def __init__(self, paper: SimpleNamespace | None = None) -> None:
        self.paper = paper

    def get_paper(self, _paper_id):
        return self.paper


class _FakeAgentTaskRepository:
    def __init__(self) -> None:
        self.records: dict[UUID, SimpleNamespace] = {}
        self._counter = 0

    def create(
        self,
        paper_id: UUID,
        task_type: str,
        user_instruction: str | None = None,
        input_json: object = None,
    ) -> SimpleNamespace:
        self._counter += 1
        record_id = uuid4()
        record = SimpleNamespace(
            id=record_id,
            paper_id=paper_id,
            task_type=task_type,
            status="queued",
            user_instruction=user_instruction,
            input_json=input_json,
            steps_json=None,
            result_markdown=None,
            citations_json=None,
            provider=None,
            model=None,
            error_message=None,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
            completed_at=None,
        )
        self.records[record_id] = record
        return record

    def get_by_id(self, task_id: UUID) -> SimpleNamespace | None:
        return self.records.get(task_id)

    def list_by_paper_id(self, paper_id: UUID) -> list[SimpleNamespace]:
        return [r for r in self.records.values() if r.paper_id == paper_id]

    def update_status(
        self,
        task_id: UUID,
        status: str,
        **kwargs: Any,
    ) -> SimpleNamespace:
        record = self.records[task_id]
        record.status = status
        for key, value in kwargs.items():
            setattr(record, key, value)
        record.updated_at = datetime.now(timezone.utc)
        return record

    def delete_by_paper_id(self, paper_id: UUID) -> None:
        to_delete = [rid for rid, r in self.records.items() if r.paper_id == paper_id]
        for rid in to_delete:
            del self.records[rid]


class _FakePaperMapRepository:
    def __init__(self, *, paper_map: SimpleNamespace | None = None) -> None:
        self.paper_map = paper_map

    def get_by_paper_id(self, _paper_id):
        return self.paper_map


class _FakeRetrievalService:
    def __init__(self, chunks: list[RetrievedChunk] | None = None) -> None:
        self.chunks = chunks or []
        self.calls: list[tuple] = []

    def search(self, paper_id, request):
        self.calls.append((paper_id, request))
        return RetrievalResponse(
            paper_id=paper_id,
            query=request.query,
            mode="hybrid",
            top_k=request.top_k,
            chunks=self.chunks,
        )


class _FixedAgentProvider:
    model_name = "mock-fixed-agent"

    def __init__(self, result: AgentProviderResult) -> None:
        self.result = result
        self.calls: list[dict] = []

    def generate_reading_brief(self, **kwargs) -> AgentProviderResult:
        self.calls.append(kwargs)
        return self.result


class _RaisingAgentProvider:
    model_name = "mock-raising-agent"

    def __init__(self, exc: Exception) -> None:
        self.exc = exc

    def generate_reading_brief(self, **kwargs) -> AgentProviderResult:
        raise self.exc


def _enqueue_ok(task_id: UUID) -> None:
    pass


def _enqueue_fail(task_id: UUID) -> None:
    raise RuntimeError("queue unavailable")


def _make_paper(
    paper_id: UUID,
    *,
    status: str = "ready",
    embedding_status: str = "ready",
) -> SimpleNamespace:
    return SimpleNamespace(
        id=paper_id,
        status=status,
        embedding_status=embedding_status,
    )


def _make_settings(**overrides: Any) -> SimpleNamespace:
    defaults = {
        "agent_provider": "mock",
        "agent_model": "qwen-plus",
        "agent_temperature": 0.0,
        "agent_top_k_per_query": 3,
        "agent_max_context_chars": 4000,
    }
    defaults.update(overrides)
    return SimpleNamespace(**defaults)


def _make_chunk(
    paper_id: UUID,
    *,
    chunk_index: int = 0,
    text: str = "Evidence text from paper.",
) -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id=uuid4(),
        paper_id=paper_id,
        chunk_index=chunk_index,
        page_start=1,
        page_end=1,
        section="Method",
        text=text,
        char_count=len(text),
        vector_score=0.8,
        lexical_score=0.4,
        final_score=0.9,
        rank=chunk_index + 1,
    )


# ---------------------------------------------------------------------------
# AgentTaskService tests
# ---------------------------------------------------------------------------

def test_create_task_paper_not_found() -> None:
    repo = _FakeAgentTaskRepository()
    service = AgentTaskService(
        session=SimpleNamespace(),
        settings=_make_settings(),
        paper_repository=_FakePaperRepository(None),
        agent_task_repository=repo,
        enqueue_fn=_enqueue_ok,
    )
    with pytest.raises(AgentTaskServiceError) as exc_info:
        service.create_task(uuid4(), CreateAgentTaskRequest(task_type="reading_brief"))

    assert exc_info.value.code == "paper_not_found"
    assert exc_info.value.status_code == 404


def test_create_task_paper_not_ready() -> None:
    paper_id = uuid4()
    service = AgentTaskService(
        session=SimpleNamespace(),
        settings=_make_settings(),
        paper_repository=_FakePaperRepository(_make_paper(paper_id, status="parsing")),
        agent_task_repository=_FakeAgentTaskRepository(),
        enqueue_fn=_enqueue_ok,
    )
    with pytest.raises(AgentTaskServiceError) as exc_info:
        service.create_task(paper_id, CreateAgentTaskRequest(task_type="reading_brief"))

    assert exc_info.value.code == "paper_not_ready_for_agent"
    assert exc_info.value.status_code == 409


def test_create_task_embedding_not_ready() -> None:
    paper_id = uuid4()
    service = AgentTaskService(
        session=SimpleNamespace(),
        settings=_make_settings(),
        paper_repository=_FakePaperRepository(
            _make_paper(paper_id, embedding_status="pending")
        ),
        agent_task_repository=_FakeAgentTaskRepository(),
        enqueue_fn=_enqueue_ok,
    )
    with pytest.raises(AgentTaskServiceError) as exc_info:
        service.create_task(paper_id, CreateAgentTaskRequest(task_type="reading_brief"))

    assert exc_info.value.code == "paper_embedding_not_ready"
    assert exc_info.value.status_code == 409


def test_create_task_unsupported_type() -> None:
    paper_id = uuid4()
    service = AgentTaskService(
        session=SimpleNamespace(),
        settings=_make_settings(),
        paper_repository=_FakePaperRepository(_make_paper(paper_id)),
        agent_task_repository=_FakeAgentTaskRepository(),
        enqueue_fn=_enqueue_ok,
    )
    with pytest.raises(AgentTaskServiceError) as exc_info:
        service.create_task(paper_id, CreateAgentTaskRequest(task_type="unknown_task"))

    assert exc_info.value.code == "unsupported_agent_task_type"
    assert exc_info.value.status_code == 400


def test_create_task_success() -> None:
    paper_id = uuid4()
    repo = _FakeAgentTaskRepository()
    service = AgentTaskService(
        session=SimpleNamespace(),
        settings=_make_settings(),
        paper_repository=_FakePaperRepository(_make_paper(paper_id)),
        agent_task_repository=repo,
        enqueue_fn=_enqueue_ok,
    )
    response = service.create_task(
        paper_id,
        CreateAgentTaskRequest(task_type="reading_brief", user_instruction="重点关注方法"),
    )

    assert response.paper_id == paper_id
    assert response.task_type == "reading_brief"
    assert response.status == "queued"
    assert response.user_instruction == "重点关注方法"
    assert len(repo.records) == 1


def test_create_task_queue_failure() -> None:
    paper_id = uuid4()
    repo = _FakeAgentTaskRepository()
    service = AgentTaskService(
        session=SimpleNamespace(),
        settings=_make_settings(),
        paper_repository=_FakePaperRepository(_make_paper(paper_id)),
        agent_task_repository=repo,
        enqueue_fn=_enqueue_fail,
    )
    response = service.create_task(
        paper_id,
        CreateAgentTaskRequest(task_type="reading_brief"),
    )

    assert response.status == "failed"
    assert "agent_queue_unavailable" in (response.error_message or "")


def test_list_tasks_paper_not_found() -> None:
    service = AgentTaskService(
        session=SimpleNamespace(),
        settings=_make_settings(),
        paper_repository=_FakePaperRepository(None),
        agent_task_repository=_FakeAgentTaskRepository(),
        enqueue_fn=_enqueue_ok,
    )
    with pytest.raises(AgentTaskServiceError) as exc_info:
        service.list_tasks(uuid4())

    assert exc_info.value.code == "paper_not_found"


def test_list_tasks_returns_only_current_paper() -> None:
    paper_a = uuid4()
    paper_b = uuid4()
    repo = _FakeAgentTaskRepository()
    repo.create(paper_a, "reading_brief")
    repo.create(paper_b, "reading_brief")
    repo.create(paper_a, "reading_brief")

    service = AgentTaskService(
        session=SimpleNamespace(),
        settings=_make_settings(),
        paper_repository=_FakePaperRepository(_make_paper(paper_a)),
        agent_task_repository=repo,
        enqueue_fn=_enqueue_ok,
    )
    response = service.list_tasks(paper_a)
    assert len(response.tasks) == 2
    assert all(t.paper_id == paper_a for t in response.tasks)


def test_get_task_success() -> None:
    paper_id = uuid4()
    repo = _FakeAgentTaskRepository()
    record = repo.create(paper_id, "reading_brief")

    service = AgentTaskService(
        session=SimpleNamespace(),
        settings=_make_settings(),
        paper_repository=_FakePaperRepository(_make_paper(paper_id)),
        agent_task_repository=repo,
        enqueue_fn=_enqueue_ok,
    )
    response = service.get_task(paper_id, record.id)
    assert response.id == record.id
    assert response.paper_id == paper_id


def test_get_task_not_found() -> None:
    paper_id = uuid4()
    service = AgentTaskService(
        session=SimpleNamespace(),
        settings=_make_settings(),
        paper_repository=_FakePaperRepository(_make_paper(paper_id)),
        agent_task_repository=_FakeAgentTaskRepository(),
        enqueue_fn=_enqueue_ok,
    )
    with pytest.raises(AgentTaskServiceError) as exc_info:
        service.get_task(paper_id, uuid4())

    assert exc_info.value.code == "agent_task_not_found"
    assert exc_info.value.status_code == 404


def test_get_task_cross_paper_blocked() -> None:
    paper_a = uuid4()
    paper_b = uuid4()
    repo = _FakeAgentTaskRepository()
    record = repo.create(paper_a, "reading_brief")

    service = AgentTaskService(
        session=SimpleNamespace(),
        settings=_make_settings(),
        paper_repository=_FakePaperRepository(_make_paper(paper_b)),
        agent_task_repository=repo,
        enqueue_fn=_enqueue_ok,
    )
    with pytest.raises(AgentTaskServiceError) as exc_info:
        service.get_task(paper_b, record.id)

    assert exc_info.value.code == "agent_task_not_found"


# ---------------------------------------------------------------------------
# ReadingAgentService tests
# ---------------------------------------------------------------------------

def test_execute_sets_running_then_completed() -> None:
    paper_id = uuid4()
    repo = _FakeAgentTaskRepository()
    record = repo.create(paper_id, "reading_brief")
    chunks = [_make_chunk(paper_id, chunk_index=i) for i in range(3)]

    provider = _FixedAgentProvider(AgentProviderResult(
        result_markdown="# 论文精读简报\n\n这篇论文主要研究了 [1] 和 [2] 的方法。",
        citations_used=["[1]", "[2]"],
    ))

    service = ReadingAgentService(
        session=SimpleNamespace(),
        settings=_make_settings(),
        retrieval_service=_FakeRetrievalService(chunks),
        provider=provider,
        paper_repository=_FakePaperRepository(_make_paper(paper_id)),
        paper_map_repository=_FakePaperMapRepository(),
        agent_task_repository=repo,
    )
    service.execute(record.id)

    final = repo.get_by_id(record.id)
    assert final.status == "completed"
    assert "论文精读简报" in final.result_markdown
    assert final.citations_json is not None
    assert len(final.citations_json) > 0
    assert final.completed_at is not None
    assert final.provider == "mock"


def test_execute_provider_failure() -> None:
    paper_id = uuid4()
    repo = _FakeAgentTaskRepository()
    record = repo.create(paper_id, "reading_brief")
    chunks = [_make_chunk(paper_id)]

    service = ReadingAgentService(
        session=SimpleNamespace(),
        settings=_make_settings(),
        retrieval_service=_FakeRetrievalService(chunks),
        provider=_RaisingAgentProvider(AgentProviderError("LLM call failed")),
        paper_repository=_FakePaperRepository(_make_paper(paper_id)),
        paper_map_repository=_FakePaperMapRepository(),
        agent_task_repository=repo,
    )
    service.execute(record.id)

    final = repo.get_by_id(record.id)
    assert final.status == "failed"
    assert "agent_generation_failed" in final.error_message


def test_execute_no_evidence() -> None:
    paper_id = uuid4()
    repo = _FakeAgentTaskRepository()
    record = repo.create(paper_id, "reading_brief")

    service = ReadingAgentService(
        session=SimpleNamespace(),
        settings=_make_settings(),
        retrieval_service=_FakeRetrievalService([]),
        provider=_FixedAgentProvider(AgentProviderResult(
            result_markdown="unused", citations_used=[],
        )),
        paper_repository=_FakePaperRepository(_make_paper(paper_id)),
        paper_map_repository=_FakePaperMapRepository(),
        agent_task_repository=repo,
    )
    service.execute(record.id)

    final = repo.get_by_id(record.id)
    assert final.status == "failed"
    assert "agent_no_evidence" in final.error_message


def test_execute_invalid_citations_filtered() -> None:
    paper_id = uuid4()
    repo = _FakeAgentTaskRepository()
    record = repo.create(paper_id, "reading_brief")
    chunks = [_make_chunk(paper_id, chunk_index=0, text="Evidence for the paper.")]

    provider = _FixedAgentProvider(AgentProviderResult(
        result_markdown="# 论文精读简报\n\n这里引用了 [1] 和无效的 [99]。",
        citations_used=["[1]", "[99]"],
    ))

    service = ReadingAgentService(
        session=SimpleNamespace(),
        settings=_make_settings(),
        retrieval_service=_FakeRetrievalService(chunks),
        provider=provider,
        paper_repository=_FakePaperRepository(_make_paper(paper_id)),
        paper_map_repository=_FakePaperMapRepository(),
        agent_task_repository=repo,
    )
    service.execute(record.id)

    final = repo.get_by_id(record.id)
    assert final.status == "completed"
    valid_ids = {c["citation_id"] for c in final.citations_json}
    assert "[1]" in valid_ids
    assert "[99]" not in valid_ids


def test_prompt_contains_constraints() -> None:
    from app.rag.agent_prompting import build_reading_brief_messages, AGENT_INSUFFICIENT_TEXT

    bundles = [
        AgentSectionBundle(
            section_key="one_sentence_summary",
            section_title="一句话概括",
            evidence_blocks=[
                AgentEvidenceBlock(
                    citation_id="[1]",
                    page_start=1,
                    page_end=2,
                    section_hint="Abstract",
                    text="Paper studies multi-step reading agents.",
                ),
            ],
        ),
    ]
    system_prompt, user_prompt = build_reading_brief_messages(
        paper_id="test-id",
        section_bundles=bundles,
        existing_paper_map_summary=None,
        user_instruction=None,
    )

    assert "中文" in system_prompt
    assert "证据" in system_prompt
    assert "[N]" in system_prompt or "引用编号" in system_prompt
    assert AGENT_INSUFFICIENT_TEXT in system_prompt
    assert "chunk_id" in system_prompt
    assert "[1]" in system_prompt
    assert "test-id" in user_prompt
    assert "one_sentence_summary" in user_prompt
