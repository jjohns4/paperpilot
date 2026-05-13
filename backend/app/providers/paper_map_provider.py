"""Provider abstraction for bounded Paper Map generation."""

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
from app.rag.paper_map_prompting import (
    PAPER_MAP_INSUFFICIENT_TEXT,
    PaperMapSectionEvidenceBundle,
    build_paper_map_messages,
)


@dataclass(frozen=True, slots=True)
class PaperMapEvidenceBlock:
    """Evidence block passed into the Paper Map provider."""

    citation_id: str
    chunk_id: str
    chunk_index: int
    page_start: int
    page_end: int
    section: str | None
    text: str


@dataclass(frozen=True, slots=True)
class PaperMapTraceInput:
    """Retrieval trace item passed into the Paper Map provider."""

    task_name: str
    query: str
    chunk_id: str
    chunk_index: int
    page_start: int
    page_end: int
    section: str | None
    rank: int
    selected_for_map: bool
    citation_id: str | None
    final_score: float
    vector_score: float | None
    lexical_score: float | None


@dataclass(frozen=True, slots=True)
class PaperMapProviderSectionItem:
    """One provider-generated Paper Map item."""

    text: str
    citation_ids: list[str]


@dataclass(frozen=True, slots=True)
class PaperMapProviderSection:
    """One provider-generated Paper Map section."""

    title: str
    summary: str
    items: list[PaperMapProviderSectionItem]
    citation_ids: list[str]


@dataclass(frozen=True, slots=True)
class PaperMapProviderResult:
    """Structured Paper Map returned by a provider."""

    one_sentence_summary: PaperMapProviderSection
    research_problem: PaperMapProviderSection
    contributions: PaperMapProviderSection
    method_pipeline: PaperMapProviderSection
    experiments: PaperMapProviderSection
    limitations: PaperMapProviderSection
    suggested_reading_path: PaperMapProviderSection
    key_terms: list[PaperMapProviderSectionItem]


class PaperMapProvider(Protocol):
    """Provider interface for bounded Paper Map generation."""

    model_name: str

    def generate_map(
        self,
        *,
        paper_id: str,
        section_bundles: list[PaperMapSectionEvidenceBundle],
    ) -> PaperMapProviderResult:
        """Return a structured Paper Map based only on the provided evidence."""


class PaperMapProviderConfigurationError(RuntimeError):
    """Raised when a Paper Map provider is selected without valid config."""


class PaperMapProviderError(RuntimeError):
    """Raised when a Paper Map provider call fails or returns invalid data."""


_NORMALIZED_CITATION_PATTERN = re.compile(
    r"\[(\d+)\]|(?:citation|cit|source|来源)\s*[_:-]?\s*(\d+)|^\s*(\d+)\s*$",
    re.IGNORECASE,
)


def _default_section_title(section_key: str) -> str:
    return section_key.replace("_", " ").title()


def _normalize_citation_ids(values: object) -> list[str]:
    if values is None:
        return []

    raw_items = values if isinstance(values, list) else [values]
    normalized: list[str] = []
    seen: set[str] = set()

    for item in raw_items:
        matches: list[str] = []
        if isinstance(item, int) and item > 0:
            matches = [str(item)]
        elif isinstance(item, float) and item.is_integer() and item > 0:
            matches = [str(int(item))]
        elif isinstance(item, str):
            stripped = item.strip()
            if not stripped:
                continue
            matches = [
                group
                for match in _NORMALIZED_CITATION_PATTERN.finditer(stripped)
                for group in match.groups()
                if group
            ]

        for match in matches:
            citation_id = f"[{int(match)}]"
            if citation_id in seen:
                continue
            seen.add(citation_id)
            normalized.append(citation_id)

    return normalized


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


def _parse_section(section_key: str, payload: object) -> PaperMapProviderSection:
    if not isinstance(payload, dict):
        return PaperMapProviderSection(
            title=_default_section_title(section_key),
            summary=PAPER_MAP_INSUFFICIENT_TEXT,
            items=[],
            citation_ids=[],
        )

    title = str(payload.get("title", "")).strip() or _default_section_title(section_key)
    summary = (
        str(payload.get("content", "")).strip()
        or str(payload.get("summary", "")).strip()
        or PAPER_MAP_INSUFFICIENT_TEXT
    )
    raw_items = payload.get("key_points", payload.get("items", []))
    if not isinstance(raw_items, list):
        raw_items = []

    items: list[PaperMapProviderSectionItem] = []
    for item in raw_items:
        if not isinstance(item, dict):
            if isinstance(item, str) and item.strip():
                items.append(
                    PaperMapProviderSectionItem(
                        text=item.strip(),
                        citation_ids=[],
                    )
                )
            continue
        items.append(
            PaperMapProviderSectionItem(
                text=(
                    str(item.get("text", "")).strip()
                    or str(item.get("content", "")).strip()
                    or PAPER_MAP_INSUFFICIENT_TEXT
                ),
                citation_ids=_normalize_citation_ids(item.get("citation_ids", [])),
            )
        )

    return PaperMapProviderSection(
        title=title,
        summary=summary,
        items=items,
        citation_ids=_normalize_citation_ids(payload.get("citation_ids", [])),
    )


def _parse_key_terms(payload: object) -> list[PaperMapProviderSectionItem]:
    if not isinstance(payload, list):
        return []

    key_terms: list[PaperMapProviderSectionItem] = []
    for item in payload:
        if not isinstance(item, dict):
            if isinstance(item, str) and item.strip():
                key_terms.append(
                    PaperMapProviderSectionItem(
                        text=item.strip(),
                        citation_ids=[],
                    )
                )
            continue
        key_terms.append(
            PaperMapProviderSectionItem(
                text=(
                    str(item.get("text", "")).strip()
                    or str(item.get("content", "")).strip()
                    or PAPER_MAP_INSUFFICIENT_TEXT
                ),
                citation_ids=_normalize_citation_ids(item.get("citation_ids", [])),
            )
        )
    return key_terms


def _provider_result_from_payload(payload: dict) -> PaperMapProviderResult:
    return PaperMapProviderResult(
        one_sentence_summary=_parse_section("one_sentence_summary", payload.get("one_sentence_summary")),
        research_problem=_parse_section("research_problem", payload.get("research_problem")),
        contributions=_parse_section("contributions", payload.get("contributions")),
        method_pipeline=_parse_section("method_pipeline", payload.get("method_pipeline")),
        experiments=_parse_section("experiments", payload.get("experiments")),
        limitations=_parse_section("limitations", payload.get("limitations")),
        suggested_reading_path=_parse_section(
            "suggested_reading_path",
            payload.get("suggested_reading_path"),
        ),
        key_terms=_parse_key_terms(payload.get("key_terms", [])),
    )


class MockPaperMapProvider:
    """Deterministic offline Paper Map provider for tests and local development."""

    _TOKEN_PATTERN = re.compile(r"[a-z0-9][a-z0-9\-]{2,}", re.IGNORECASE)

    def __init__(self) -> None:
        self.model_name = "mock-paper-map"

    @classmethod
    def _preview(cls, text: str, limit: int = 140) -> str:
        return " ".join(text.split())[:limit]

    @classmethod
    def _section_from_bundle(
        cls,
        bundle: PaperMapSectionEvidenceBundle,
        evidence_by_citation: dict[str, PaperMapEvidenceBlock],
    ) -> PaperMapProviderSection:
        citation_ids = [
            block.citation_id
            for block in bundle.evidence_blocks[: bundle.recommended_evidence_count]
            if block.citation_id in evidence_by_citation
        ]
        if not citation_ids:
            return PaperMapProviderSection(
                title=bundle.section_title,
                summary=PAPER_MAP_INSUFFICIENT_TEXT,
                items=[],
                citation_ids=[],
            )

        primary_block = evidence_by_citation[citation_ids[0]]
        summary_prefix = {
            "one_sentence_summary": "这篇论文可以先这样理解：",
            "research_problem": "这篇论文主要想解决的问题是：",
            "core_contributions": "论文的核心贡献可以概括为：",
            "method_pipeline": "论文的方法流程可以概括为：",
            "experiments_and_findings": "实验与结论主要说明：",
            "limitations": "论文的局限性与不确定点包括：",
            "reading_suggestions": "建议优先这样阅读这篇论文：",
        }.get(bundle.section_key, f"{bundle.section_title}：")
        summary = f"{summary_prefix}{cls._preview(primary_block.text)} {citation_ids[0]}"
        items = [
            PaperMapProviderSectionItem(
                text=(
                    f"这一判断可结合证据阅读："
                    f"{cls._preview(evidence_by_citation[citation_id].text)} {citation_id}"
                ),
                citation_ids=[citation_id],
            )
            for citation_id in citation_ids
        ]
        return PaperMapProviderSection(
            title=bundle.section_title,
            summary=summary,
            items=items,
            citation_ids=citation_ids,
        )

    @classmethod
    def _build_key_terms(
        cls,
        evidence_blocks: list[PaperMapEvidenceBlock],
    ) -> list[PaperMapProviderSectionItem]:
        seen_tokens: set[str] = set()
        key_terms: list[PaperMapProviderSectionItem] = []
        for block in evidence_blocks:
            for token in cls._TOKEN_PATTERN.findall(block.text.lower()):
                if token in seen_tokens:
                    continue
                seen_tokens.add(token)
                key_terms.append(
                    PaperMapProviderSectionItem(
                        text=token,
                        citation_ids=[block.citation_id],
                    )
                )
                if len(key_terms) >= 5:
                    return key_terms
        return key_terms

    def generate_map(
        self,
        *,
        paper_id: str,
        section_bundles: list[PaperMapSectionEvidenceBundle],
    ) -> PaperMapProviderResult:
        del paper_id
        evidence_by_citation = {
            block.citation_id: block
            for bundle in section_bundles
            for block in bundle.evidence_blocks
        }
        bundle_by_key = {bundle.section_key: bundle for bundle in section_bundles}

        return PaperMapProviderResult(
            one_sentence_summary=self._section_from_bundle(
                bundle_by_key["one_sentence_summary"],
                evidence_by_citation,
            ),
            research_problem=self._section_from_bundle(
                bundle_by_key["research_problem"],
                evidence_by_citation,
            ),
            contributions=self._section_from_bundle(
                bundle_by_key["core_contributions"],
                evidence_by_citation,
            ),
            method_pipeline=self._section_from_bundle(
                bundle_by_key["method_pipeline"],
                evidence_by_citation,
            ),
            experiments=self._section_from_bundle(
                bundle_by_key["experiments_and_findings"],
                evidence_by_citation,
            ),
            limitations=self._section_from_bundle(
                bundle_by_key["limitations"],
                evidence_by_citation,
            ),
            suggested_reading_path=self._section_from_bundle(
                bundle_by_key["reading_suggestions"],
                evidence_by_citation,
            ),
            key_terms=self._build_key_terms(
                [block for bundle in section_bundles for block in bundle.evidence_blocks]
            ),
        )


class _OpenAICompatiblePaperMapProvider:
    """Shared Paper Map provider for OpenAI-compatible chat completion APIs."""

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
            raise PaperMapProviderConfigurationError(missing_key_message)

        try:
            from openai import OpenAI
        except ImportError as exc:
            raise PaperMapProviderConfigurationError(
                f"The openai package is required when PAPER_MAP_PROVIDER={provider_label}.",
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
            raise PaperMapProviderConfigurationError(str(exc)) from exc

        self.model_name = model_name
        self.temperature = temperature
        self.provider_label = provider_label
        self._client = OpenAI(**client_kwargs)

    def generate_map(
        self,
        *,
        paper_id: str,
        section_bundles: list[PaperMapSectionEvidenceBundle],
    ) -> PaperMapProviderResult:
        system_prompt, user_prompt = build_paper_map_messages(
            paper_id=paper_id,
            section_bundles=section_bundles,
        )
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
                raise PaperMapProviderConfigurationError(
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
                raise PaperMapProviderConfigurationError(
                    f"Paper Map model '{self.model_name}' is unavailable or not permitted. "
                    f"Confirm PAPER_MAP_MODEL and {self.provider_label.title()} model access.",
                ) from exc
            raise PaperMapProviderError(f"Paper Map provider call failed: {exc}") from exc

        try:
            payload = json.loads(_extract_message_content(response.choices[0].message.content))
        except Exception as exc:
            raise PaperMapProviderError(
                "Paper Map provider returned invalid JSON output.",
            ) from exc

        return _provider_result_from_payload(payload)


class DashScopePaperMapProvider(_OpenAICompatiblePaperMapProvider):
    """DashScope/Qwen-backed provider for structured Paper Map generation."""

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
            missing_key_message=(
                "DASHSCOPE_API_KEY is required when PAPER_MAP_PROVIDER=dashscope."
            ),
            provider_label="dashscope",
            outbound_proxy=outbound_proxy,
            trust_env_proxy=trust_env_proxy,
        )


class OpenAIPaperMapProvider(_OpenAICompatiblePaperMapProvider):
    """Optional OpenAI Paper Map compatibility provider."""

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
            missing_key_message="OPENAI_API_KEY must be configured when PAPER_MAP_PROVIDER=openai.",
            provider_label="openai",
            outbound_proxy=outbound_proxy,
            trust_env_proxy=trust_env_proxy,
        )


def get_paper_map_provider(settings: Settings) -> PaperMapProvider:
    """Instantiate the configured Paper Map provider."""

    provider_name = settings.paper_map_provider.strip().lower()
    if provider_name == "mock":
        return MockPaperMapProvider()
    if provider_name == "dashscope":
        return DashScopePaperMapProvider(
            api_key=settings.dashscope_api_key,
            base_url=settings.dashscope_base_url,
            model_name=settings.paper_map_model,
            temperature=settings.paper_map_temperature,
            outbound_proxy=settings.paperpilot_outbound_proxy,
            trust_env_proxy=settings.paperpilot_trust_env_proxy,
        )
    if provider_name == "openai":
        return OpenAIPaperMapProvider(
            api_key=settings.openai_api_key,
            model_name=settings.paper_map_model,
            temperature=settings.paper_map_temperature,
            outbound_proxy=settings.paperpilot_outbound_proxy,
            trust_env_proxy=settings.paperpilot_trust_env_proxy,
        )
    raise PaperMapProviderConfigurationError(
        f"Unsupported PAPER_MAP_PROVIDER value: {settings.paper_map_provider}",
    )
