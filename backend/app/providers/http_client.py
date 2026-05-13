"""HTTP client helper for OpenAI-compatible providers."""

from __future__ import annotations

import httpx

from app.core.outbound_proxy import normalize_outbound_proxy


def build_openai_compatible_http_client(
    *,
    outbound_proxy: str | None,
    trust_env_proxy: bool,
) -> httpx.Client:
    """Create an httpx client with PaperPilot outbound proxy rules."""

    normalized_proxy = normalize_outbound_proxy(outbound_proxy)
    client_kwargs: dict[str, object] = {
        "trust_env": trust_env_proxy,
    }
    if normalized_proxy is not None:
        client_kwargs["proxy"] = normalized_proxy
    return httpx.Client(**client_kwargs)
