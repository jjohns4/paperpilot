"""Unit tests for parsing service failure handling."""

from types import SimpleNamespace
from uuid import uuid4

from app.services.parsing_service import ParsingService


class _FakeSession:
    def __init__(self) -> None:
        self.rollback_calls = 0

    def rollback(self) -> None:
        self.rollback_calls += 1


def test_parsing_service_marks_paper_failed_on_parser_error(monkeypatch) -> None:
    paper_id = uuid4()
    paper = SimpleNamespace(
        id=paper_id,
        status="parsing",
        error_message=None,
        storage_path="storage/uploads/example/original.pdf",
    )

    session = _FakeSession()
    service = ParsingService(session=session, settings=SimpleNamespace())
    service.paper_repository = SimpleNamespace(get_paper=lambda _: paper)

    updated_states: list[tuple[str, str | None]] = []

    def fake_update_status(target_paper_id, *, status, error_message):
        assert target_paper_id == paper_id
        paper.status = status
        paper.error_message = error_message
        updated_states.append((status, error_message))
        return paper

    monkeypatch.setattr(service, "_update_paper_status", fake_update_status)
    monkeypatch.setattr(
        "app.services.parsing_service.parse_pdf",
        lambda _: (_ for _ in ()).throw(RuntimeError("parser exploded")),
    )

    result = service.parse_paper(paper_id)

    assert session.rollback_calls == 1
    assert result.status == "failed"
    assert result.error_message == "Unexpected parsing failure: parser exploded"
    assert updated_states == [("failed", "Unexpected parsing failure: parser exploded")]
