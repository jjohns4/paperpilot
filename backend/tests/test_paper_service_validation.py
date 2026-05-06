"""Unit tests for upload validation helpers."""

import asyncio
from types import SimpleNamespace

import pytest

from app.services.paper_service import (
    PaperService,
    PaperUploadValidationError,
    validate_non_empty_upload,
    validate_pdf_upload_metadata,
    validate_upload_size,
)


def test_validate_pdf_upload_metadata_accepts_standard_pdf() -> None:
    assert validate_pdf_upload_metadata("paper.pdf", "application/pdf") == "paper.pdf"


def test_validate_pdf_upload_metadata_sanitizes_path_like_filename() -> None:
    assert validate_pdf_upload_metadata("../paper.pdf", "application/pdf") == "paper.pdf"


def test_validate_pdf_upload_metadata_accepts_octet_stream_for_pdf_name() -> None:
    assert (
        validate_pdf_upload_metadata("paper.PDF", "application/octet-stream")
        == "paper.PDF"
    )


def test_validate_pdf_upload_metadata_rejects_non_pdf_extension() -> None:
    with pytest.raises(PaperUploadValidationError):
        validate_pdf_upload_metadata("notes.txt", "text/plain")


def test_validate_upload_size_rejects_oversized_payload() -> None:
    with pytest.raises(PaperUploadValidationError):
        validate_upload_size(51 * 1024 * 1024, 50)


def test_validate_non_empty_upload_rejects_zero_bytes() -> None:
    with pytest.raises(PaperUploadValidationError):
        validate_non_empty_upload(0)


class _FakeUploadFile:
    def __init__(self, content: bytes = b"%PDF-1.4\n") -> None:
        self.filename = "paper.pdf"
        self.content_type = "application/pdf"
        self._content = content
        self._offset = 0
        self.closed = False

    async def seek(self, offset: int) -> None:
        self._offset = offset

    async def read(self, size: int = -1) -> bytes:
        if size < 0:
            size = len(self._content) - self._offset
        chunk = self._content[self._offset : self._offset + size]
        self._offset += len(chunk)
        return chunk

    async def close(self) -> None:
        self.closed = True


class _FakePaperRepository:
    def __init__(self) -> None:
        self.create_statuses: list[str] = []
        self.saved_papers: list[SimpleNamespace] = []

    def create_paper(self, **kwargs) -> SimpleNamespace:
        self.create_statuses.append(kwargs["status"])
        return SimpleNamespace(
            id=kwargs["paper_id"],
            status=kwargs["status"],
            error_message=kwargs.get("error_message"),
        )

    def save(self, paper: SimpleNamespace) -> SimpleNamespace:
        self.saved_papers.append(
            SimpleNamespace(
                id=paper.id,
                status=paper.status,
                error_message=paper.error_message,
            )
        )
        return paper


def _make_service(tmp_path, repository: _FakePaperRepository) -> PaperService:
    settings = SimpleNamespace(upload_dir=str(tmp_path), upload_max_mb=50)
    service = PaperService(session=SimpleNamespace(), settings=settings)
    service.repository = repository
    return service


def test_upload_paper_creates_parsing_record_before_enqueue(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repository = _FakePaperRepository()
    service = _make_service(tmp_path, repository)
    enqueued_paper_ids: list[str] = []

    def fake_enqueue(paper_id) -> None:
        enqueued_paper_ids.append(str(paper_id))

    monkeypatch.setattr("app.services.paper_service.enqueue_parse_paper", fake_enqueue)

    upload_file = _FakeUploadFile()
    paper = asyncio.run(service.upload_paper(upload_file))

    assert repository.create_statuses == ["parsing"]
    assert repository.saved_papers == []
    assert paper.status == "parsing"
    assert enqueued_paper_ids == [str(paper.id)]
    assert upload_file.closed is True


def test_upload_paper_reverts_to_uploaded_when_enqueue_fails(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repository = _FakePaperRepository()
    service = _make_service(tmp_path, repository)

    def fake_enqueue(_paper_id) -> None:
        raise RuntimeError("redis unavailable")

    monkeypatch.setattr("app.services.paper_service.enqueue_parse_paper", fake_enqueue)

    upload_file = _FakeUploadFile()
    paper = asyncio.run(service.upload_paper(upload_file))

    assert repository.create_statuses == ["parsing"]
    assert len(repository.saved_papers) == 1
    assert repository.saved_papers[0].status == "uploaded"
    assert (
        repository.saved_papers[0].error_message
        == "Parsing queue is unavailable. The paper was uploaded but not queued for parsing."
    )
    assert paper.status == "uploaded"
    assert (
        paper.error_message
        == "Parsing queue is unavailable. The paper was uploaded but not queued for parsing."
    )
    assert upload_file.closed is True
