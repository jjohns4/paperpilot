"""Unit tests for protected paper file resolution."""

from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

from app.services.paper_service import PaperService


class _FakePaperRepository:
    def __init__(self, paper) -> None:
        self.paper = paper

    def get_paper(self, _paper_id):
        return self.paper


def _make_service(tmp_path: Path, paper) -> PaperService:
    service = PaperService(
        session=SimpleNamespace(),
        settings=SimpleNamespace(upload_dir=str(tmp_path / "uploads"), upload_max_mb=50),
    )
    service.repository = _FakePaperRepository(paper)
    return service


def test_get_paper_file_path_resolves_safe_pdf_path(tmp_path: Path) -> None:
    paper_id = uuid4()
    paper_dir = tmp_path / "uploads" / str(paper_id)
    paper_dir.mkdir(parents=True)
    pdf_path = paper_dir / "original.pdf"
    pdf_path.write_bytes(b"%PDF-1.4\n")

    service = _make_service(
        tmp_path,
        SimpleNamespace(id=paper_id, stored_filename="original.pdf"),
    )

    assert service.get_paper_file_path(paper_id) == pdf_path.resolve()


def test_get_paper_file_path_rejects_path_escape_attempt(tmp_path: Path) -> None:
    paper_id = uuid4()
    paper_dir = tmp_path / "uploads" / str(paper_id)
    paper_dir.mkdir(parents=True)
    outside_path = tmp_path / "escape.pdf"
    outside_path.write_bytes(b"%PDF-1.4\n")

    service = _make_service(
        tmp_path,
        SimpleNamespace(id=paper_id, stored_filename="../escape.pdf"),
    )

    assert service.get_paper_file_path(paper_id) is None
    assert outside_path.exists()


def test_get_paper_file_path_returns_none_when_file_missing(tmp_path: Path) -> None:
    paper_id = uuid4()
    paper_dir = tmp_path / "uploads" / str(paper_id)
    paper_dir.mkdir(parents=True)

    service = _make_service(
        tmp_path,
        SimpleNamespace(id=paper_id, stored_filename="original.pdf"),
    )

    assert service.get_paper_file_path(paper_id) is None
