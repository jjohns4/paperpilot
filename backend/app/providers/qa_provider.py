"""QA provider abstraction for grounded answers over retrieved evidence."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Protocol

from pydantic import SecretStr

from app.core.config import Settings
from app.core.outbound_proxy import (
    OUTBOUND_PROXY_PRODUCT_ERROR_MESSAGE,
    OutboundProxyConfigurationError,
    is_proxy_configuration_error,
)
from app.providers.http_client import build_openai_compatible_http_client
from app.rag.qa_prompting import UNSUPPORTED_ANSWER_TEXT, build_qa_messages


@dataclass(frozen=True, slots=True)
class QAEvidenceBlock:
    """Evidence block passed into the QA provider."""

    citation_id: str
    chunk_id: str
    chunk_index: int
    page_start: int
    page_end: int
    section: str | None
    text: str


@dataclass(frozen=True, slots=True)
class QAProviderResult:
    """Structured answer returned from a QA provider."""

    answer: str
    unsupported: bool
    cited_citation_ids: list[str]


class QAProvider(Protocol):
    """Provider interface for grounded QA over evidence blocks."""

    model_name: str

    def generate_answer(
        self,
        question: str,
        evidence_blocks: list[QAEvidenceBlock],
    ) -> QAProviderResult:
        """Return a grounded answer based only on the provided evidence."""


class QAProviderConfigurationError(RuntimeError):
    """Raised when a QA provider is selected without valid config."""


class QAProviderError(RuntimeError):
    """Raised when a QA provider call fails or returns invalid data."""


def _tokenize(text: str) -> set[str]:
    return {token for token in re.findall(r"[a-z0-9]+", text.lower()) if len(token) > 2}


def _resolve_api_key(api_key: SecretStr | str | None) -> str:
    if isinstance(api_key, SecretStr):
        return api_key.get_secret_value().strip()
    return str(api_key or "").strip()


def _extract_message_content(content: object) -> str:
    if isinstance(content, str):
        return content

    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            text_value = getattr(item, "text", None)
            if isinstance(text_value, str):
                parts.append(text_value)
                continue
            if isinstance(item, dict) and isinstance(item.get("text"), str):
                parts.append(item["text"])
        return "".join(parts)

    return ""


_INLINE_CITATION_PATTERN = re.compile(r"\[(\d+)\]")


def _normalize_citation_values(values: object) -> list[str]:
    normalized: list[str] = []

    if values is None:
        return normalized

    raw_items: list[object]
    if isinstance(values, list):
        raw_items = values
    else:
        raw_items = [values]

    for item in raw_items:
        if isinstance(item, int) and item > 0:
            normalized.append(f"[{item}]")
            continue
        if isinstance(item, str):
            stripped = item.strip()
            if not stripped:
                continue
            bracket_matches = _INLINE_CITATION_PATTERN.findall(stripped)
            if bracket_matches:
                normalized.extend(f"[{match}]" for match in bracket_matches)
                continue
            if stripped.isdigit():
                normalized.append(f"[{stripped}]")
                continue
        elif isinstance(item, float) and item.is_integer() and item > 0:
            normalized.append(f"[{int(item)}]")

    deduped: list[str] = []
    seen: set[str] = set()
    for citation_id in normalized:
        if citation_id in seen:
            continue
        seen.add(citation_id)
        deduped.append(citation_id)
    return deduped


def _extract_inline_citation_ids(answer: str) -> list[str]:
    return _normalize_citation_values(
        [f"[{match}]" for match in _INLINE_CITATION_PATTERN.findall(answer)]
    )


def _coerce_unsupported(value: object) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in {"true", "1", "yes"}:
            return True
        if normalized in {"false", "0", "no"}:
            return False
    return bool(value)


class MockQAProvider:
    """Deterministic offline QA provider for tests and local development."""

    def __init__(self) -> None:
        self.model_name = "mock-qa"

    def generate_answer(
        self,
        question: str,
        evidence_blocks: list[QAEvidenceBlock],
    ) -> QAProviderResult:
        if not evidence_blocks:
            return QAProviderResult(
                answer=UNSUPPORTED_ANSWER_TEXT,
                unsupported=True,
                cited_citation_ids=[],
            )

        question_tokens = _tokenize(question)
        scored_blocks: list[tuple[int, QAEvidenceBlock]] = []
        for block in evidence_blocks:
            overlap = len(question_tokens & _tokenize(block.text))
            if overlap > 0:
                scored_blocks.append((overlap, block))

        if not scored_blocks:
            return QAProviderResult(
                answer=UNSUPPORTED_ANSWER_TEXT,
                unsupported=True,
                cited_citation_ids=[],
            )

        scored_blocks.sort(key=lambda item: (-item[0], item[1].citation_id))
        selected_blocks = [block for _, block in scored_blocks[:2]]
        answer_parts = []
        for block in selected_blocks:
            preview = " ".join(block.text.split())[:180]
            answer_parts.append(f"证据显示：{preview} {block.citation_id}")

        return QAProviderResult(
            answer="根据论文证据，" + "；".join(answer_parts),
            unsupported=False,
            cited_citation_ids=[block.citation_id for block in selected_blocks],
        )


class _OpenAICompatibleQAProvider:
    """Shared QA provider for OpenAI-compatible chat completion APIs."""

    def __init__(
        self,
        api_key: SecretStr | str | None,
        base_url: str | None,
        model_name: str,
        temperature: float,
        missing_key_message: str,
        provider_label: str,
        outbound_proxy: str | None = None,
        trust_env_proxy: bool = False,
    ) -> None:
        resolved_api_key = _resolve_api_key(api_key)

        if not resolved_api_key:
            raise QAProviderConfigurationError(missing_key_message)

        try:
            from openai import OpenAI
        except ImportError as exc:
            raise QAProviderConfigurationError(
                f"The openai package is required when QA_PROVIDER={provider_label}.",
            ) from exc

        client_kwargs = {"api_key": resolved_api_key}
        if base_url is not None:
            client_kwargs["base_url"] = base_url
        try:
            client_kwargs["http_client"] = build_openai_compatible_http_client(
                outbound_proxy=outbound_proxy,
                trust_env_proxy=trust_env_proxy,
            )
        except OutboundProxyConfigurationError as exc:
            raise QAProviderConfigurationError(str(exc)) from exc

        self.model_name = model_name
        self.temperature = temperature
        self.provider_label = provider_label
        self._client = OpenAI(**client_kwargs)

    def generate_answer(
        self,
        question: str,
        evidence_blocks: list[QAEvidenceBlock],
    ) -> QAProviderResult:
        system_prompt, user_prompt = build_qa_messages(question, evidence_blocks)

        try:
            response = self._client.chat.completions.create(
                model=self.model_name,
                temperature=self.temperature,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                response_format={"type": "json_object"},
            )
        except Exception as exc:
            if is_proxy_configuration_error(exc):
                raise QAProviderConfigurationError(
                    OUTBOUND_PROXY_PRODUCT_ERROR_MESSAGE,
                ) from exc
            lowered = str(exc).lower()
            if any(
                marker in lowered
                for marker in (
                    "model",
                    "not found",
                    "does not exist",
                    "access",
                    "permission",
                    "unsupported",
                )
            ):
                raise QAProviderConfigurationError(
                    f"QA model '{self.model_name}' is unavailable or not permitted. "
                    f"Confirm QA_MODEL and {self.provider_label.title()} model access.",
                ) from exc
            raise QAProviderError(f"QA provider call failed: {exc}") from exc

        try:
            payload = json.loads(_extract_message_content(response.choices[0].message.content))
        except Exception as exc:
            raise QAProviderError("QA provider returned invalid JSON output.") from exc

        answer = str(payload.get("answer", "")).strip()
        unsupported = _coerce_unsupported(payload.get("unsupported", False))
        cited_citation_ids = _normalize_citation_values(payload.get("citation_ids"))
        cited_citation_ids.extend(
            citation_id
            for citation_id in _normalize_citation_values(payload.get("citations"))
            if citation_id not in cited_citation_ids
        )
        cited_citation_ids.extend(
            citation_id
            for citation_id in _extract_inline_citation_ids(answer)
            if citation_id not in cited_citation_ids
        )

        if unsupported:
            answer = UNSUPPORTED_ANSWER_TEXT

        if not answer:
            raise QAProviderError("QA provider returned an empty answer.")

        return QAProviderResult(
            answer=answer,
            unsupported=unsupported,
            cited_citation_ids=cited_citation_ids,
        )


class DashScopeQAProvider(_OpenAICompatibleQAProvider):
    """DashScope/Qwen-backed QA provider using OpenAI-compatible chat completions."""

    def __init__(
        self,
        api_key: SecretStr | str | None,
        base_url: str,
        model_name: str,
        temperature: float,
        outbound_proxy: str | None = None,
        trust_env_proxy: bool = False,
    ) -> None:
        super().__init__(
            api_key=api_key,
            base_url=base_url,
            model_name=model_name,
            temperature=temperature,
            missing_key_message="DASHSCOPE_API_KEY is required when QA_PROVIDER=dashscope.",
            provider_label="dashscope",
            outbound_proxy=outbound_proxy,
            trust_env_proxy=trust_env_proxy,
        )


class OpenAIQAProvider(_OpenAICompatibleQAProvider):
    """Optional OpenAI QA compatibility provider."""

    def __init__(
        self,
        api_key: SecretStr | str | None,
        model_name: str,
        temperature: float,
        outbound_proxy: str | None = None,
        trust_env_proxy: bool = False,
    ) -> None:
        super().__init__(
            api_key=api_key,
            base_url=None,
            model_name=model_name,
            temperature=temperature,
            missing_key_message="OPENAI_API_KEY must be configured when QA_PROVIDER=openai.",
            provider_label="openai",
            outbound_proxy=outbound_proxy,
            trust_env_proxy=trust_env_proxy,
        )


def get_qa_provider(settings: Settings) -> QAProvider:
    """Instantiate the configured QA provider."""

    provider_name = settings.qa_provider.strip().lower()
    if provider_name == "mock":
        return MockQAProvider()
    if provider_name == "dashscope":
        return DashScopeQAProvider(
            api_key=settings.dashscope_api_key,
            base_url=settings.dashscope_base_url,
            model_name=settings.qa_model,
            temperature=settings.qa_temperature,
            outbound_proxy=settings.paperpilot_outbound_proxy,
            trust_env_proxy=settings.paperpilot_trust_env_proxy,
        )
    if provider_name == "openai":
        return OpenAIQAProvider(
            api_key=settings.openai_api_key,
            model_name=settings.qa_model,
            temperature=settings.qa_temperature,
            outbound_proxy=settings.paperpilot_outbound_proxy,
            trust_env_proxy=settings.paperpilot_trust_env_proxy,
        )
    raise QAProviderConfigurationError(
        f"Unsupported QA_PROVIDER value: {settings.qa_provider}",
    )
