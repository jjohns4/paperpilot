"""Tests for provider outbound proxy hardening."""

from __future__ import annotations

import sys
from importlib import import_module
from types import ModuleType

import pytest

from app.core.config import Settings
from app.providers.agent_provider import get_agent_provider
from app.providers.embedding_provider import get_embedding_provider
from app.providers.http_client import build_openai_compatible_http_client
from app.providers.paper_map_provider import get_paper_map_provider
from app.providers.qa_provider import get_qa_provider


def test_build_openai_compatible_http_client_ignores_env_proxy_by_default(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ALL_PROXY", "socks://127.0.0.1:7897/")

    client = build_openai_compatible_http_client(
        outbound_proxy=None,
        trust_env_proxy=False,
    )

    try:
        assert client._trust_env is False
    finally:
        client.close()


def test_build_openai_compatible_http_client_uses_explicit_proxy(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured_kwargs: dict[str, object] = {}

    class FakeClient:
        def __init__(self, **kwargs: object) -> None:
            captured_kwargs.update(kwargs)

        def close(self) -> None:
            return None

    provider_http_client = import_module("app.providers.http_client")
    monkeypatch.setattr(provider_http_client.httpx, "Client", FakeClient)

    client = build_openai_compatible_http_client(
        outbound_proxy="http://127.0.0.1:7899",
        trust_env_proxy=False,
    )

    assert isinstance(client, FakeClient)
    assert captured_kwargs == {
        "proxy": "http://127.0.0.1:7899",
        "trust_env": False,
    }


@pytest.mark.parametrize(
    ("provider_module", "provider_getter", "settings_kwargs"),
    [
        (
            "app.providers.embedding_provider",
            get_embedding_provider,
            {
                "embedding_provider": "dashscope",
                "dashscope_api_key": "test-key",
            },
        ),
        (
            "app.providers.qa_provider",
            get_qa_provider,
            {
                "qa_provider": "dashscope",
                "dashscope_api_key": "test-key",
            },
        ),
        (
            "app.providers.paper_map_provider",
            get_paper_map_provider,
            {
                "paper_map_provider": "dashscope",
                "dashscope_api_key": "test-key",
            },
        ),
        (
            "app.providers.agent_provider",
            get_agent_provider,
            {
                "agent_provider": "dashscope",
                "dashscope_api_key": "test-key",
            },
        ),
    ],
)
def test_get_provider_passes_explicit_outbound_proxy_to_http_client(
    monkeypatch: pytest.MonkeyPatch,
    provider_module: str,
    provider_getter,
    settings_kwargs: dict[str, str],
) -> None:
    sentinel_http_client = object()
    captured_builder_kwargs: list[dict[str, object]] = []
    captured_client_kwargs: list[dict[str, object]] = []

    def fake_builder(*, outbound_proxy: str | None, trust_env_proxy: bool) -> object:
        captured_builder_kwargs.append(
            {
                "outbound_proxy": outbound_proxy,
                "trust_env_proxy": trust_env_proxy,
            }
        )
        return sentinel_http_client

    class FakeOpenAI:
        def __init__(self, **kwargs: object) -> None:
            captured_client_kwargs.append(kwargs)

    monkeypatch.setattr(
        import_module(provider_module),
        "build_openai_compatible_http_client",
        fake_builder,
    )
    fake_module = ModuleType("openai")
    fake_module.OpenAI = FakeOpenAI
    monkeypatch.setitem(sys.modules, "openai", fake_module)

    settings = Settings(
        _env_file=None,
        paperpilot_outbound_proxy="http://127.0.0.1:7899",
        paperpilot_trust_env_proxy=False,
        **settings_kwargs,
    )

    provider_getter(settings)

    assert captured_builder_kwargs == [
        {
            "outbound_proxy": "http://127.0.0.1:7899",
            "trust_env_proxy": False,
        }
    ]
    assert captured_client_kwargs[0]["http_client"] is sentinel_http_client
