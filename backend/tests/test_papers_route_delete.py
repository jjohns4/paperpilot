"""Route-level tests for protected paper deletion."""

from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException
from pydantic import SecretStr

from app.api.routes import papers as paper_routes
from app.core.config import Settings
from app.schemas.paper import PaperDeleteResponse
from app.services.paper_service import PaperServiceError


def test_delete_paper_route_returns_structured_response(monkeypatch: pytest.MonkeyPatch) -> None:
    paper_id = uuid4()

    class _FakePaperService:
        def __init__(self, session, settings) -> None:
            self.session = session
            self.settings = settings

        def delete_paper(self, received_paper_id):
            assert received_paper_id == paper_id
            return {"deleted": True, "paper_id": received_paper_id}

    monkeypatch.setattr(paper_routes, "PaperService", _FakePaperService)

    response = paper_routes.delete_paper(
        paper_id,
        session=SimpleNamespace(),
        settings=Settings(paperpilot_access_token=SecretStr("expected-token")),
    )

    assert isinstance(response, PaperDeleteResponse)
    assert response.deleted is True
    assert response.paper_id == paper_id


def test_delete_paper_route_returns_structured_not_found(monkeypatch: pytest.MonkeyPatch) -> None:
    paper_id = uuid4()

    class _FakePaperService:
        def __init__(self, session, settings) -> None:
            self.session = session
            self.settings = settings

        def delete_paper(self, received_paper_id):
            raise PaperServiceError(
                "paper_not_found",
                f"Paper {received_paper_id} was not found.",
                404,
            )

    monkeypatch.setattr(paper_routes, "PaperService", _FakePaperService)

    with pytest.raises(HTTPException) as exc_info:
        paper_routes.delete_paper(
            paper_id,
            session=SimpleNamespace(),
            settings=Settings(paperpilot_access_token=SecretStr("expected-token")),
        )

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == {
        "error": {
            "code": "paper_not_found",
            "message": f"Paper {paper_id} was not found.",
        }
    }
