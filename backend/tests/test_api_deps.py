"""Unit tests for protected API dependencies."""

import pytest
from fastapi import HTTPException
from pydantic import SecretStr

from app.api.deps import require_beta_access_token
from app.core.config import Settings


def test_require_beta_access_token_returns_503_when_unconfigured(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "app.api.deps.get_settings",
        lambda: Settings(paperpilot_access_token=None),
    )

    with pytest.raises(HTTPException) as exc_info:
        require_beta_access_token("change-me-local-beta-token")

    assert exc_info.value.status_code == 503


def test_require_beta_access_token_returns_401_when_request_token_is_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "app.api.deps.get_settings",
        lambda: Settings(paperpilot_access_token=SecretStr("expected-token")),
    )

    with pytest.raises(HTTPException) as exc_info:
        require_beta_access_token(None)

    assert exc_info.value.status_code == 401


def test_require_beta_access_token_returns_401_when_request_token_is_invalid(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "app.api.deps.get_settings",
        lambda: Settings(paperpilot_access_token=SecretStr("expected-token")),
    )

    with pytest.raises(HTTPException) as exc_info:
        require_beta_access_token("wrong-token")

    assert exc_info.value.status_code == 401


def test_require_beta_access_token_allows_valid_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "app.api.deps.get_settings",
        lambda: Settings(paperpilot_access_token=SecretStr("expected-token")),
    )

    assert require_beta_access_token("expected-token") is None
