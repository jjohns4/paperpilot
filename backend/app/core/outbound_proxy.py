"""Validation helpers and user-facing messages for outbound model proxy config."""

from __future__ import annotations

from urllib.parse import urlparse

SUPPORTED_OUTBOUND_PROXY_SCHEMES = {"http", "https"}
UNSUPPORTED_OUTBOUND_PROXY_SCHEMES = {"socks", "socks4", "socks5"}

OUTBOUND_PROXY_VALIDATION_MESSAGE = (
    "PaperPilot only supports http/https outbound proxy. "
    "For Clash Verge, use Http(s) proxy port, e.g. http://127.0.0.1:7899."
)
OUTBOUND_PROXY_PRODUCT_ERROR_MESSAGE = (
    "模型服务连接失败：代理配置不兼容。"
    "请在 .env 中使用 PAPERPILOT_OUTBOUND_PROXY=http://127.0.0.1:7899，或留空直连。"
)

_PROXY_CONFIGURATION_ERROR_MARKERS = (
    "unknown scheme for proxy url",
    "proxy url had no scheme",
    "invalid proxy",
    "unsupported proxy",
    "proxy keys should use proper url forms",
    "socks://",
    "socks4://",
    "socks5://",
)


class OutboundProxyConfigurationError(RuntimeError):
    """Raised when PaperPilot outbound proxy settings are invalid or unsupported."""


def normalize_outbound_proxy(value: object) -> str | None:
    """Normalize and validate the optional outbound proxy URL."""

    if value is None:
        return None

    if not isinstance(value, str):
        raise ValueError(OUTBOUND_PROXY_VALIDATION_MESSAGE)

    normalized = value.strip()
    if not normalized:
        return None

    parsed = urlparse(normalized)
    if not parsed.scheme:
        raise ValueError(
            "PAPERPILOT_OUTBOUND_PROXY must include http:// or https:// scheme. "
            + OUTBOUND_PROXY_VALIDATION_MESSAGE,
        )

    scheme = parsed.scheme.lower()
    if scheme in UNSUPPORTED_OUTBOUND_PROXY_SCHEMES:
        raise ValueError(OUTBOUND_PROXY_VALIDATION_MESSAGE)
    if scheme not in SUPPORTED_OUTBOUND_PROXY_SCHEMES:
        raise ValueError(OUTBOUND_PROXY_VALIDATION_MESSAGE)
    if not parsed.netloc:
        raise ValueError(
            "PAPERPILOT_OUTBOUND_PROXY must include a hostname and port. "
            + OUTBOUND_PROXY_VALIDATION_MESSAGE,
        )

    return normalized


def is_proxy_configuration_error(exc: BaseException) -> bool:
    """Return whether an exception looks like an invalid proxy configuration."""

    lowered = str(exc).lower()
    return any(marker in lowered for marker in _PROXY_CONFIGURATION_ERROR_MARKERS)
