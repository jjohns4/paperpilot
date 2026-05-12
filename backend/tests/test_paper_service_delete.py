"""Unit tests for paper deletion behavior."""

from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.services.paper_service import PaperService, PaperServiceError


class _FakeSession:
    def __init__(self) -> None:
        self.commit_calls = 0
        self.rollback_calls = 0

    def commit(self) -> None:
        self.commit_calls += 1

    def rollback(self) -> None:
        self.rollback_calls += 1


class _FakePaperRepository:
    def __init__(
        self,
        paper: SimpleNamespace | None,
        *,
        delete_result: bool = True,
        delete_error: Exception | None = None,
    ) -> None:
        self.paper = paper
        self.delete_result = delete_result
        self.delete_error = delete_error
        self.deleted_paper_ids: list[object] = []

    def get_paper(self, _paper_id):
        return self.paper

    def delete_paper(self, paper_id):
        self.deleted_paper_ids.append(paper_id)
        if self.delete_error is not None:
            raise self.delete_error
        if self.delete_result:
            self.paper = None
        return self.delete_result


class _FakeContentRepository:
    def __init__(self) -> None:
        self.deleted_paper_ids: list[object] = []

    def delete_existing_content(self, paper_id) -> None:
        self.deleted_paper_ids.append(paper_id)


class _FakePaperMapRepository:
    def __init__(self, *, delete_error: Exception | None = None) -> None:
        self.delete_error = delete_error
        self.deleted_paper_ids: list[object] = []

    def delete_by_paper_id(self, paper_id) -> None:
        self.deleted_paper_ids.append(paper_id)
        if self.delete_error is not None:
            raise self.delete_error


class _FakePaperQARepository:
    def __init__(self) -> None:
        self.deleted_paper_ids: list[object] = []

    def delete_by_paper_id(self, paper_id) -> None:
        self.deleted_paper_ids.append(paper_id)


class _FakePaperNoteRepository:
    def __init__(self) -> None:
        self.deleted_paper_ids: list[object] = []

    def delete_by_paper_id(self, paper_id) -> None:
        self.deleted_paper_ids.append(paper_id)


class _FakeAgentTaskRepository:
    def __init__(self) -> None:
        self.deleted_paper_ids: list[object] = []

    def delete_by_paper_id(self, paper_id) -> None:
        self.deleted_paper_ids.append(paper_id)


def _make_service(
    tmp_path: Path,
    *,
    paper: SimpleNamespace | None,
    delete_result: bool = True,
    delete_error: Exception | None = None,
    map_delete_error: Exception | None = None,
):
    session = _FakeSession()
    service = PaperService(
        session=session,
        settings=SimpleNamespace(upload_dir=str(tmp_path / "uploads"), upload_max_mb=50),
    )
    service.repository = _FakePaperRepository(
        paper,
        delete_result=delete_result,
        delete_error=delete_error,
    )
    service.content_repository = _FakeContentRepository()
    service.paper_map_repository = _FakePaperMapRepository(delete_error=map_delete_error)
    service.paper_note_repository = _FakePaperNoteRepository()
    service.paper_qa_repository = _FakePaperQARepository()
    service.agent_task_repository = _FakeAgentTaskRepository()
    return service, session


def _make_paper(paper_id):
    return SimpleNamespace(
        id=paper_id,
        storage_path=f"storage/uploads/{paper_id}/original.pdf",
    )


def test_delete_paper_returns_not_found_for_missing_paper(tmp_path: Path) -> None:
    service, session = _make_service(tmp_path, paper=None)

    with pytest.raises(PaperServiceError) as exc_info:
        service.delete_paper(uuid4())

    assert exc_info.value.code == "paper_not_found"
    assert exc_info.value.status_code == 404
    assert session.commit_calls == 0
    assert session.rollback_calls == 0


def test_delete_paper_removes_related_content_and_storage(tmp_path: Path) -> None:
    paper_id = uuid4()
    storage_dir = tmp_path / "uploads" / str(paper_id)
    storage_dir.mkdir(parents=True)
    (storage_dir / "original.pdf").write_bytes(b"%PDF-1.4\n")
    outside_dir = tmp_path / "outside" / str(paper_id)
    outside_dir.mkdir(parents=True)
    (outside_dir / "keep.txt").write_text("keep", encoding="utf-8")

    service, session = _make_service(tmp_path, paper=_make_paper(paper_id))

    response = service.delete_paper(paper_id)

    assert response == {"deleted": True, "paper_id": paper_id}
    assert service.agent_task_repository.deleted_paper_ids == [paper_id]
    assert service.paper_map_repository.deleted_paper_ids == [paper_id]
    assert service.paper_note_repository.deleted_paper_ids == [paper_id]
    assert service.paper_qa_repository.deleted_paper_ids == [paper_id]
    assert service.content_repository.deleted_paper_ids == [paper_id]
    assert service.repository.deleted_paper_ids == [paper_id]
    assert session.commit_calls == 1
    assert session.rollback_calls == 0
    assert not storage_dir.exists()
    assert outside_dir.exists()


def test_delete_paper_succeeds_when_storage_directory_is_missing(tmp_path: Path) -> None:
    paper_id = uuid4()
    service, session = _make_service(tmp_path, paper=_make_paper(paper_id))

    response = service.delete_paper(paper_id)

    assert response == {"deleted": True, "paper_id": paper_id}
    assert session.commit_calls == 1
    assert session.rollback_calls == 0


def test_delete_paper_rolls_back_transaction_on_failure(tmp_path: Path) -> None:
    paper_id = uuid4()
    storage_dir = tmp_path / "uploads" / str(paper_id)
    storage_dir.mkdir(parents=True)
    (storage_dir / "original.pdf").write_bytes(b"%PDF-1.4\n")
    service, session = _make_service(
        tmp_path,
        paper=_make_paper(paper_id),
        map_delete_error=RuntimeError("database write failed"),
    )

    with pytest.raises(RuntimeError, match="database write failed"):
        service.delete_paper(paper_id)

    assert session.commit_calls == 0
    assert session.rollback_calls == 1
    assert storage_dir.exists()
