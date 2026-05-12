"""Unit tests for per-paper note service."""

from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.schemas.note import NoteAppendRequest, NoteUpdateRequest
from app.services.note_service import NoteService, NoteServiceError


class _FakePaperRepository:
    def __init__(self, paper: SimpleNamespace | None) -> None:
        self.paper = paper

    def get_paper(self, _paper_id):
        return self.paper


class _FakeNoteRepository:
    def __init__(self, *, note: SimpleNamespace | None = None) -> None:
        self.note = note
        self.upsert_calls: list[tuple[object, str]] = []

    def get_by_paper_id(self, paper_id):
        if self.note and self.note.paper_id == paper_id:
            return self.note
        return None

    def upsert(self, paper_id, content_markdown):
        self.upsert_calls.append((paper_id, content_markdown))
        self.note = SimpleNamespace(
            paper_id=paper_id,
            content_markdown=content_markdown,
            created_at="2026-05-12T00:00:00Z",
            updated_at="2026-05-12T00:00:00Z",
        )
        return self.note

    def delete_by_paper_id(self, paper_id):
        if self.note and self.note.paper_id == paper_id:
            self.note = None


def _make_paper(paper_id=None):
    return SimpleNamespace(id=paper_id or uuid4())


def _make_note(paper_id, content="# My Notes"):
    return SimpleNamespace(
        paper_id=paper_id,
        content_markdown=content,
        created_at="2026-05-12T00:00:00Z",
        updated_at="2026-05-12T00:00:00Z",
    )


def _build_service(
    *,
    paper=None,
    note=None,
):
    return NoteService(
        session=SimpleNamespace(),
        settings=SimpleNamespace(),
        paper_repository=_FakePaperRepository(paper),
        note_repository=_FakeNoteRepository(note=note),
    )


def test_get_note_paper_not_found() -> None:
    service = _build_service(paper=None)

    with pytest.raises(NoteServiceError) as exc_info:
        service.get_note(uuid4())

    assert exc_info.value.code == "paper_not_found"
    assert exc_info.value.status_code == 404


def test_get_note_returns_empty_when_no_record() -> None:
    paper_id = uuid4()
    service = _build_service(paper=_make_paper(paper_id))

    result = service.get_note(paper_id)

    assert result.paper_id == paper_id
    assert result.content_markdown == ""
    assert result.created_at is None
    assert result.updated_at is None


def test_get_note_returns_existing_record() -> None:
    paper_id = uuid4()
    service = _build_service(
        paper=_make_paper(paper_id),
        note=_make_note(paper_id, "# Hello"),
    )

    result = service.get_note(paper_id)

    assert result.paper_id == paper_id
    assert result.content_markdown == "# Hello"


def test_save_note_paper_not_found() -> None:
    service = _build_service(paper=None)

    with pytest.raises(NoteServiceError) as exc_info:
        service.save_note(uuid4(), NoteUpdateRequest(content_markdown="test"))

    assert exc_info.value.code == "paper_not_found"
    assert exc_info.value.status_code == 404


def test_save_note_creates_new_record() -> None:
    paper_id = uuid4()
    service = _build_service(paper=_make_paper(paper_id))

    result = service.save_note(paper_id, NoteUpdateRequest(content_markdown="# New note"))

    assert result.paper_id == paper_id
    assert result.content_markdown == "# New note"


def test_save_note_updates_existing_record() -> None:
    paper_id = uuid4()
    service = _build_service(
        paper=_make_paper(paper_id),
        note=_make_note(paper_id, "old content"),
    )

    result = service.save_note(paper_id, NoteUpdateRequest(content_markdown="new content"))

    assert result.content_markdown == "new content"


def test_save_note_with_empty_string() -> None:
    paper_id = uuid4()
    service = _build_service(paper=_make_paper(paper_id))

    result = service.save_note(paper_id, NoteUpdateRequest(content_markdown=""))

    assert result.content_markdown == ""


def test_append_note_paper_not_found() -> None:
    service = _build_service(paper=None)

    with pytest.raises(NoteServiceError) as exc_info:
        service.append_note(uuid4(), NoteAppendRequest(content_markdown="test"))

    assert exc_info.value.code == "paper_not_found"


def test_append_note_to_empty_creates_content() -> None:
    paper_id = uuid4()
    service = _build_service(paper=_make_paper(paper_id))

    result = service.append_note(
        paper_id,
        NoteAppendRequest(title="Section 1", content_markdown="Some text"),
    )

    assert result.content_markdown == "## Section 1\n\nSome text"


def test_append_note_to_existing_adds_separator() -> None:
    paper_id = uuid4()
    service = _build_service(
        paper=_make_paper(paper_id),
        note=_make_note(paper_id, "existing"),
    )

    result = service.append_note(
        paper_id,
        NoteAppendRequest(title="New", content_markdown="appended"),
    )

    assert result.content_markdown == "existing\n\n---\n\n## New\n\nappended"


def test_append_note_without_title() -> None:
    paper_id = uuid4()
    service = _build_service(paper=_make_paper(paper_id))

    result = service.append_note(
        paper_id,
        NoteAppendRequest(content_markdown="plain text"),
    )

    assert result.content_markdown == "plain text"


def test_append_note_exceeds_max_length() -> None:
    paper_id = uuid4()
    service = _build_service(
        paper=_make_paper(paper_id),
        note=_make_note(paper_id, "x" * 199_990),
    )

    with pytest.raises(NoteServiceError) as exc_info:
        service.append_note(
            paper_id,
            NoteAppendRequest(content_markdown="y" * 100),
        )

    assert exc_info.value.code == "note_content_too_long"
    assert exc_info.value.status_code == 400


def test_multi_paper_note_isolation() -> None:
    paper_a_id = uuid4()
    paper_b_id = uuid4()

    note_repo_a = _FakeNoteRepository()
    service_a = NoteService(
        session=SimpleNamespace(),
        settings=SimpleNamespace(),
        paper_repository=_FakePaperRepository(_make_paper(paper_a_id)),
        note_repository=note_repo_a,
    )
    service_a.save_note(paper_a_id, NoteUpdateRequest(content_markdown="Note A"))

    note_repo_b = _FakeNoteRepository()
    service_b = NoteService(
        session=SimpleNamespace(),
        settings=SimpleNamespace(),
        paper_repository=_FakePaperRepository(_make_paper(paper_b_id)),
        note_repository=note_repo_b,
    )
    service_b.save_note(paper_b_id, NoteUpdateRequest(content_markdown="Note B"))

    result_a = service_a.get_note(paper_a_id)
    result_b = service_b.get_note(paper_b_id)

    assert result_a.content_markdown == "Note A"
    assert result_b.content_markdown == "Note B"
    assert result_a.paper_id != result_b.paper_id


def test_note_update_request_max_length() -> None:
    with pytest.raises(Exception):
        NoteUpdateRequest(content_markdown="x" * 200_001)
