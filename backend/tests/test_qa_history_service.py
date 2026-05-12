"""Unit tests for persisted QA history behavior."""

from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.schemas.paper import QAAnswer, QACitationPreview, QAEvidencePreview
from app.services.qa_history_service import QAHistoryService, QAHistoryServiceError


class _FakePaperRepository:
    def __init__(self, existing_paper_ids: set[object]) -> None:
        self.existing_paper_ids = existing_paper_ids

    def get_paper(self, paper_id):
        if paper_id in self.existing_paper_ids:
            return SimpleNamespace(id=paper_id)
        return None


class _FakeQAHistoryRepository:
    def __init__(self) -> None:
        self.records: list[SimpleNamespace] = []
        self.deleted_paper_ids: list[object] = []

    def create_interaction(
        self,
        *,
        paper_id,
        question,
        answer,
        status,
        error_code,
        error_message,
        citations_json,
        evidence_json,
    ):
        record = SimpleNamespace(
            id=uuid4(),
            paper_id=paper_id,
            question=question,
            answer=answer,
            status=status,
            error_code=error_code,
            error_message=error_message,
            citations_json=citations_json,
            evidence_json=evidence_json,
            created_at=datetime.now(timezone.utc),
        )
        self.records.append(record)
        return record

    def list_by_paper_id(self, paper_id):
        return [record for record in self.records if record.paper_id == paper_id]

    def delete_by_paper_id(self, paper_id):
        self.deleted_paper_ids.append(paper_id)
        before = len(self.records)
        self.records = [record for record in self.records if record.paper_id != paper_id]
        return before - len(self.records)


class _FakeSession:
    def __init__(self) -> None:
        self.commit_calls = 0
        self.rollback_calls = 0

    def commit(self) -> None:
        self.commit_calls += 1

    def rollback(self) -> None:
        self.rollback_calls += 1


class _FailingCommitSession(_FakeSession):
    def commit(self) -> None:
        super().commit()
        raise RuntimeError("commit failed")


def _make_answer(paper_id, *, unsupported: bool) -> QAAnswer:
    return QAAnswer(
        paper_id=paper_id,
        query="这篇论文主要解决什么问题？",
        answer=(
            "论文中未找到足够证据回答这个问题。"
            if unsupported
            else "这篇论文主要解决有依据问答问题 [1]。"
        ),
        unsupported=unsupported,
        reason_code="retrieval_no_evidence" if unsupported else None,
        citations=[] if unsupported else [
            QACitationPreview(
                citation_id="[1]",
                page_start=3,
                page_end=3,
                page_label="第 3 页",
                section="Introduction",
                quote_preview="This paper studies grounded question answering.",
            )
        ],
        evidence_chunks=[] if unsupported else [
            QAEvidencePreview(
                citation_id="[1]",
                page_start=3,
                page_end=3,
                page_label="第 3 页",
                section="Introduction",
                text="This paper studies grounded question answering.",
            )
        ],
        retrieval_mode="hybrid",
        top_k=5,
    )


def test_save_answer_persists_answered_history() -> None:
    paper_id = uuid4()
    repository = _FakeQAHistoryRepository()
    service = QAHistoryService(
        _FakeSession(),
        settings=SimpleNamespace(),
        paper_repository=_FakePaperRepository({paper_id}),
        repository=repository,
    )

    interaction = service.save_answer(paper_id, _make_answer(paper_id, unsupported=False))

    assert interaction.status == "answered"
    assert interaction.question == "这篇论文主要解决什么问题？"
    assert interaction.citations[0].citation_id == "[1]"
    assert repository.records[0].citations_json[0]["quote_preview"].startswith("This paper")


def test_save_answer_persists_unsupported_history() -> None:
    paper_id = uuid4()
    repository = _FakeQAHistoryRepository()
    service = QAHistoryService(
        _FakeSession(),
        settings=SimpleNamespace(),
        paper_repository=_FakePaperRepository({paper_id}),
        repository=repository,
    )

    interaction = service.save_answer(paper_id, _make_answer(paper_id, unsupported=True))

    assert interaction.status == "unsupported"
    assert interaction.error_code == "retrieval_no_evidence"
    assert interaction.citations == []


def test_list_history_returns_only_current_paper_records() -> None:
    first_paper_id = uuid4()
    second_paper_id = uuid4()
    repository = _FakeQAHistoryRepository()
    service = QAHistoryService(
        _FakeSession(),
        settings=SimpleNamespace(),
        paper_repository=_FakePaperRepository({first_paper_id, second_paper_id}),
        repository=repository,
    )
    service.save_answer(first_paper_id, _make_answer(first_paper_id, unsupported=False))
    service.save_answer(second_paper_id, _make_answer(second_paper_id, unsupported=True))

    interactions = service.list_history(first_paper_id)

    assert len(interactions) == 1
    assert interactions[0].paper_id == first_paper_id


def test_clear_history_deletes_only_current_paper_records() -> None:
    first_paper_id = uuid4()
    second_paper_id = uuid4()
    session = _FakeSession()
    repository = _FakeQAHistoryRepository()
    service = QAHistoryService(
        session,
        settings=SimpleNamespace(),
        paper_repository=_FakePaperRepository({first_paper_id, second_paper_id}),
        repository=repository,
    )
    service.save_answer(first_paper_id, _make_answer(first_paper_id, unsupported=False))
    service.save_answer(second_paper_id, _make_answer(second_paper_id, unsupported=False))

    response = service.clear_history(first_paper_id)

    assert response["deleted_count"] == 1
    assert repository.deleted_paper_ids == [first_paper_id]
    assert len(repository.list_by_paper_id(second_paper_id)) == 1
    assert session.commit_calls == 1


def test_clear_history_rolls_back_when_commit_fails() -> None:
    paper_id = uuid4()
    session = _FailingCommitSession()
    repository = _FakeQAHistoryRepository()
    service = QAHistoryService(
        session,
        settings=SimpleNamespace(),
        paper_repository=_FakePaperRepository({paper_id}),
        repository=repository,
    )
    repository.records.append(
        SimpleNamespace(
            id=uuid4(),
            paper_id=paper_id,
            question="q",
            answer="a",
            status="answered",
            error_code=None,
            error_message=None,
            citations_json=[],
            evidence_json=[],
            created_at=datetime.now(timezone.utc),
        )
    )

    with pytest.raises(RuntimeError, match="commit failed"):
        service.clear_history(paper_id)

    assert session.rollback_calls >= 1


def test_history_service_returns_structured_not_found() -> None:
    service = QAHistoryService(
        _FakeSession(),
        settings=SimpleNamespace(),
        paper_repository=_FakePaperRepository(set()),
        repository=_FakeQAHistoryRepository(),
    )

    with pytest.raises(QAHistoryServiceError) as exc_info:
        service.list_history(uuid4())

    assert exc_info.value.code == "paper_not_found"


def test_saved_history_does_not_expose_raw_embeddings() -> None:
    paper_id = uuid4()
    repository = _FakeQAHistoryRepository()
    service = QAHistoryService(
        _FakeSession(),
        settings=SimpleNamespace(),
        paper_repository=_FakePaperRepository({paper_id}),
        repository=repository,
    )

    interaction = service.save_answer(paper_id, _make_answer(paper_id, unsupported=False))
    dumped = interaction.model_dump()

    assert "embedding" not in dumped["evidence"][0]
