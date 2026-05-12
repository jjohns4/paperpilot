"""Route-level tests for persisted QA history endpoints."""

from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException
from pydantic import SecretStr

from app.api.deps import require_beta_access_token
from app.api.routes import papers as paper_routes
from app.core.config import Settings
from app.schemas.paper import (
    QAAnswer,
    QACitationPreview,
    QAEvidencePreview,
    QAHistoryClearResponse,
    QAHistoryResponse,
)
from app.services.qa_history_service import QAHistoryServiceError


def _settings() -> Settings:
    return Settings(_env_file=None, paperpilot_access_token=SecretStr("expected-token"))


def _make_answer(paper_id) -> QAAnswer:
    return QAAnswer(
        paper_id=paper_id,
        query="这篇论文主要解决什么问题？",
        answer="这篇论文主要解决有依据问答问题 [1]。",
        unsupported=False,
        citations=[
            QACitationPreview(
                citation_id="[1]",
                page_start=3,
                page_end=3,
                page_label="第 3 页",
                section="Introduction",
                quote_preview="This paper studies grounded question answering.",
            )
        ],
        evidence_chunks=[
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


def test_papers_router_keeps_beta_token_dependency() -> None:
    dependencies = [dependency.dependency for dependency in paper_routes.router.dependencies]

    assert require_beta_access_token in dependencies


def test_ask_route_saves_answered_history(monkeypatch: pytest.MonkeyPatch) -> None:
    paper_id = uuid4()
    interaction_id = uuid4()
    saved_calls: list[tuple[object, object]] = []

    class _FakeQAService:
        def __init__(self, session, settings) -> None:
            self.session = session
            self.settings = settings

        def ask_question(self, received_paper_id, request):
            assert received_paper_id == paper_id
            assert request.query == "这篇论文主要解决什么问题？"
            return _make_answer(received_paper_id)

    class _FakeQAHistoryService:
        def __init__(self, session, settings) -> None:
            self.session = session
            self.settings = settings

        def ensure_paper_exists(self, received_paper_id) -> None:
            assert received_paper_id == paper_id

        def save_answer(self, received_paper_id, answer):
            saved_calls.append((received_paper_id, answer))
            return SimpleNamespace(
                id=interaction_id,
                created_at=datetime(2026, 5, 10, tzinfo=timezone.utc),
            )

    monkeypatch.setattr(paper_routes, "QAService", _FakeQAService)
    monkeypatch.setattr(paper_routes, "QAHistoryService", _FakeQAHistoryService)

    response = paper_routes.ask_paper_question(
        paper_id,
        request=SimpleNamespace(
            query="这篇论文主要解决什么问题？",
            top_k=5,
            retrieval_mode="hybrid",
        ),
        session=SimpleNamespace(),
        settings=_settings(),
    )

    assert response.interaction_id == interaction_id
    assert response.created_at == datetime(2026, 5, 10, tzinfo=timezone.utc)
    assert len(saved_calls) == 1


def test_ask_route_saves_unsupported_history(monkeypatch: pytest.MonkeyPatch) -> None:
    paper_id = uuid4()
    saved_calls: list[tuple[object, object]] = []

    class _FakeQAService:
        def __init__(self, session, settings) -> None:
            self.session = session
            self.settings = settings

        def ask_question(self, received_paper_id, request):
            assert received_paper_id == paper_id
            return QAAnswer(
                paper_id=received_paper_id,
                query=request.query,
                answer="论文中未找到足够证据回答这个问题。",
                unsupported=True,
                reason_code="retrieval_no_evidence",
                citations=[],
                evidence_chunks=[],
                retrieval_mode="hybrid",
                top_k=5,
            )

    class _FakeQAHistoryService:
        def __init__(self, session, settings) -> None:
            self.session = session
            self.settings = settings

        def ensure_paper_exists(self, received_paper_id) -> None:
            assert received_paper_id == paper_id

        def save_answer(self, received_paper_id, answer):
            saved_calls.append((received_paper_id, answer))
            return SimpleNamespace(
                id=uuid4(),
                created_at=datetime(2026, 5, 10, tzinfo=timezone.utc),
            )

    monkeypatch.setattr(paper_routes, "QAService", _FakeQAService)
    monkeypatch.setattr(paper_routes, "QAHistoryService", _FakeQAHistoryService)

    response = paper_routes.ask_paper_question(
        paper_id,
        request=SimpleNamespace(
            query="这篇论文主要解决什么问题？",
            top_k=5,
            retrieval_mode="hybrid",
        ),
        session=SimpleNamespace(),
        settings=_settings(),
    )

    assert response.unsupported is True
    assert len(saved_calls) == 1


def test_get_qa_history_route_returns_current_paper_history(monkeypatch: pytest.MonkeyPatch) -> None:
    paper_id = uuid4()

    class _FakeQAHistoryService:
        def __init__(self, session, settings) -> None:
            self.session = session
            self.settings = settings

        def list_history(self, received_paper_id):
            assert received_paper_id == paper_id
            return [
                {
                    "id": uuid4(),
                    "paper_id": received_paper_id,
                    "question": "这篇论文主要解决什么问题？",
                    "answer": "这篇论文主要解决有依据问答问题 [1]。",
                    "status": "answered",
                    "error_code": None,
                    "error_message": None,
                    "citations": [
                        {
                            "citation_id": "[1]",
                            "page_start": 3,
                            "page_end": 3,
                            "page_label": "第 3 页",
                            "section": "Introduction",
                            "quote_preview": "This paper studies grounded question answering.",
                        }
                    ],
                    "evidence": [
                        {
                            "citation_id": "[1]",
                            "page_start": 3,
                            "page_end": 3,
                            "page_label": "第 3 页",
                            "section": "Introduction",
                            "text": "This paper studies grounded question answering.",
                        }
                    ],
                    "created_at": datetime(2026, 5, 10, tzinfo=timezone.utc),
                }
            ]

    monkeypatch.setattr(paper_routes, "QAHistoryService", _FakeQAHistoryService)

    response = paper_routes.get_paper_qa_history(
        paper_id,
        session=SimpleNamespace(),
        settings=_settings(),
    )

    assert isinstance(response, QAHistoryResponse)
    assert len(response.interactions) == 1
    assert "embedding" not in response.interactions[0].model_dump()["evidence"][0]


def test_clear_qa_history_route_returns_structured_response(monkeypatch: pytest.MonkeyPatch) -> None:
    paper_id = uuid4()

    class _FakeQAHistoryService:
        def __init__(self, session, settings) -> None:
            self.session = session
            self.settings = settings

        def clear_history(self, received_paper_id):
            assert received_paper_id == paper_id
            return {
                "deleted": True,
                "paper_id": received_paper_id,
                "deleted_count": 2,
                "message": "当前论文的问答记录已清空。",
            }

    monkeypatch.setattr(paper_routes, "QAHistoryService", _FakeQAHistoryService)

    response = paper_routes.clear_paper_qa_history(
        paper_id,
        session=SimpleNamespace(),
        settings=_settings(),
    )

    assert isinstance(response, QAHistoryClearResponse)
    assert response.deleted is True
    assert response.deleted_count == 2


def test_clear_qa_history_route_returns_structured_not_found(monkeypatch: pytest.MonkeyPatch) -> None:
    paper_id = uuid4()

    class _FakeQAHistoryService:
        def __init__(self, session, settings) -> None:
            self.session = session
            self.settings = settings

        def clear_history(self, received_paper_id):
            raise QAHistoryServiceError(
                "paper_not_found",
                f"Paper {received_paper_id} was not found.",
                404,
            )

    monkeypatch.setattr(paper_routes, "QAHistoryService", _FakeQAHistoryService)

    with pytest.raises(HTTPException) as exc_info:
        paper_routes.clear_paper_qa_history(
            paper_id,
            session=SimpleNamespace(),
            settings=_settings(),
        )

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == {
        "error": {
            "code": "paper_not_found",
            "message": f"Paper {paper_id} was not found.",
        }
    }


def test_qa_history_routes_return_structured_not_found(monkeypatch: pytest.MonkeyPatch) -> None:
    paper_id = uuid4()

    class _FakeQAHistoryService:
        def __init__(self, session, settings) -> None:
            self.session = session
            self.settings = settings

        def list_history(self, received_paper_id):
            raise QAHistoryServiceError(
                "paper_not_found",
                f"Paper {received_paper_id} was not found.",
                404,
            )

    monkeypatch.setattr(paper_routes, "QAHistoryService", _FakeQAHistoryService)

    with pytest.raises(HTTPException) as exc_info:
        paper_routes.get_paper_qa_history(
            paper_id,
            session=SimpleNamespace(),
            settings=_settings(),
        )

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == {
        "error": {
            "code": "paper_not_found",
            "message": f"Paper {paper_id} was not found.",
        }
    }
