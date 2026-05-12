"""Route-level tests for protected paper file download."""

from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException
from pydantic import SecretStr

from app.api import deps as api_deps
from app.api.routes import papers as paper_routes
from app.core.config import Settings


def _settings() -> Settings:
    return Settings(_env_file=None, paperpilot_access_token=SecretStr("expected-token"))


def test_get_paper_file_route_returns_inline_pdf(
    tmp_path: Path,
    monkeypatch,
) -> None:
    paper_id = uuid4()
    paper_dir = tmp_path / str(paper_id)
    paper_dir.mkdir(parents=True)
    pdf_path = paper_dir / "original.pdf"
    pdf_path.write_bytes(b"%PDF-1.4\n%test")

    class _FakePaperService:
        def __init__(self, session, settings) -> None:
            self.session = session
            self.settings = settings

        def get_paper(self, received_paper_id):
            assert received_paper_id == paper_id
            return SimpleNamespace(id=paper_id)

        def get_paper_file_path(self, received_paper_id):
            assert received_paper_id == paper_id
            return pdf_path

    original_service = paper_routes.PaperService
    paper_routes.PaperService = _FakePaperService  # type: ignore[assignment]
    monkeypatch.setattr(api_deps, "get_settings", lambda: _settings())
    try:
        response = paper_routes.get_paper_file(
            paper_id,
            session=SimpleNamespace(),
            settings=_settings(),
        )
    finally:
        paper_routes.PaperService = original_service  # type: ignore[assignment]

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.headers["content-disposition"].startswith("inline")
    assert response.path == pdf_path


def test_get_paper_file_route_requires_beta_token(
    tmp_path: Path,
    monkeypatch,
) -> None:
    paper_id = uuid4()

    class _FakePaperService:
        def __init__(self, session, settings) -> None:
            self.session = session
            self.settings = settings

        def get_paper(self, received_paper_id):
            return SimpleNamespace(id=paper_id)

        def get_paper_file_path(self, received_paper_id):
            return tmp_path / "should-not-be-used.pdf"

    original_service = paper_routes.PaperService
    paper_routes.PaperService = _FakePaperService  # type: ignore[assignment]
    monkeypatch.setattr(api_deps, "get_settings", lambda: _settings())
    try:
        with pytest.raises(HTTPException) as exc_info:
            api_deps.require_beta_access_token()
    finally:
        paper_routes.PaperService = original_service  # type: ignore[assignment]

    assert exc_info.value.status_code == 401
    assert exc_info.value.detail == {
        "error": {
            "code": "invalid_beta_access_token",
            "message": "Missing or invalid X-PaperPilot-Access-Token header.",
        }
    }


def test_get_paper_file_route_returns_not_found_for_missing_paper(monkeypatch) -> None:
    paper_id = uuid4()

    class _FakePaperService:
        def __init__(self, session, settings) -> None:
            self.session = session
            self.settings = settings

        def get_paper(self, _received_paper_id):
            return None

        def get_paper_file_path(self, _received_paper_id):
            raise AssertionError("should not resolve file path when paper is missing")

    original_service = paper_routes.PaperService
    paper_routes.PaperService = _FakePaperService  # type: ignore[assignment]
    monkeypatch.setattr(api_deps, "get_settings", lambda: _settings())
    try:
        with pytest.raises(HTTPException) as exc_info:
            paper_routes.get_paper_file(
                paper_id,
                session=SimpleNamespace(),
                settings=_settings(),
            )
    finally:
        paper_routes.PaperService = original_service  # type: ignore[assignment]

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == {
        "error": {
            "code": "paper_not_found",
            "message": f"Paper {paper_id} was not found.",
        }
    }


def test_get_paper_file_route_returns_not_found_for_missing_file(
    tmp_path: Path,
    monkeypatch,
) -> None:
    paper_id = uuid4()

    class _FakePaperService:
        def __init__(self, session, settings) -> None:
            self.session = session
            self.settings = settings

        def get_paper(self, received_paper_id):
            assert received_paper_id == paper_id
            return SimpleNamespace(id=paper_id)

        def get_paper_file_path(self, received_paper_id):
            assert received_paper_id == paper_id
            return None

    original_service = paper_routes.PaperService
    paper_routes.PaperService = _FakePaperService  # type: ignore[assignment]
    monkeypatch.setattr(api_deps, "get_settings", lambda: _settings())
    try:
        with pytest.raises(HTTPException) as exc_info:
            paper_routes.get_paper_file(
                paper_id,
                session=SimpleNamespace(),
                settings=_settings(),
            )
    finally:
        paper_routes.PaperService = original_service  # type: ignore[assignment]

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == {
        "error": {
            "code": "paper_file_not_found",
            "message": f"PDF file for paper {paper_id} was not found.",
        }
    }


def test_get_paper_file_route_rejects_path_escape(
    tmp_path: Path,
    monkeypatch,
) -> None:
    paper_id = uuid4()
    escaped_file = tmp_path / "escape.pdf"
    escaped_file.write_bytes(b"%PDF-1.4\n%escape")

    class _FakePaperService:
        def __init__(self, session, settings) -> None:
            self.session = session
            self.settings = settings

        def get_paper(self, received_paper_id):
            assert received_paper_id == paper_id
            return SimpleNamespace(id=paper_id)

        def get_paper_file_path(self, received_paper_id):
            assert received_paper_id == paper_id
            return None

    original_service = paper_routes.PaperService
    paper_routes.PaperService = _FakePaperService  # type: ignore[assignment]
    monkeypatch.setattr(api_deps, "get_settings", lambda: _settings())
    try:
        with pytest.raises(HTTPException) as exc_info:
            paper_routes.get_paper_file(
                paper_id,
                session=SimpleNamespace(),
                settings=_settings(),
            )
    finally:
        paper_routes.PaperService = original_service  # type: ignore[assignment]

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail["error"]["code"] == "paper_file_not_found"
    assert escaped_file.exists()
