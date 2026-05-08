"""Provider abstraction for bounded Paper Map generation."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Protocol

from pydantic import SecretStr

from app.core.config import Settings
from app.rag.paper_map_prompting import (
    PAPER_MAP_INSUFFICIENT_TEXT,
    PAPER_MAP_SECTION_KEYS,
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
        evidence_blocks: list[PaperMapEvidenceBlock],
        retrieval_trace: list[PaperMapTraceInput],
        section_titles: dict[str, str],
    ) -> PaperMapProviderResult:
        """Return a structured Paper Map based only on the provided evidence."""


class PaperMapProviderConfigurationError(RuntimeError):
    """Raised when a Paper Map provider is selected without valid config."""


class PaperMapProviderError(RuntimeError):
    """Raised when a Paper Map provider call fails or returns invalid data."""


def _normalize_citation_ids(values: object) -> list[str]:
    if not isinstance(values, list) or not all(isinstance(item, str) for item in values):
        raise PaperMapProviderError("Paper Map provider returned invalid citation ids.")
    return list(values)


def _parse_section(section_key: str, payload: object) -> PaperMapProviderSection:
    if not isinstance(payload, dict):
        raise PaperMapProviderError(
            f"Paper Map provider returned an invalid section payload for {section_key}.",
        )

    title = str(payload.get("title", "")).strip() or section_key.replace("_", " ").title()
    summary = str(payload.get("summary", "")).strip() or PAPER_MAP_INSUFFICIENT_TEXT
    raw_items = payload.get("items", [])
    if not isinstance(raw_items, list):
        raise PaperMapProviderError(
            f"Paper Map provider returned invalid items for {section_key}.",
        )

    items: list[PaperMapProviderSectionItem] = []
    for item in raw_items:
        if not isinstance(item, dict):
            raise PaperMapProviderError(
                f"Paper Map provider returned an invalid item for {section_key}.",
            )
        items.append(
            PaperMapProviderSectionItem(
                text=str(item.get("text", "")).strip() or PAPER_MAP_INSUFFICIENT_TEXT,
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
        raise PaperMapProviderError("Paper Map provider returned invalid key_terms.")

    key_terms: list[PaperMapProviderSectionItem] = []
    for item in payload:
        if not isinstance(item, dict):
            raise PaperMapProviderError("Paper Map provider returned an invalid key_terms item.")
        key_terms.append(
            PaperMapProviderSectionItem(
                text=str(item.get("text", "")).strip() or PAPER_MAP_INSUFFICIENT_TEXT,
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
    def _collect_task_citations(
        cls,
        retrieval_trace: list[PaperMapTraceInput],
    ) -> dict[str, list[str]]:
        task_citations: dict[str, list[str]] = {}
        for item in retrieval_trace:
            if not item.selected_for_map or not item.citation_id:
                continue
            task_citations.setdefault(item.task_name, [])
            if item.citation_id not in task_citations[item.task_name]:
                task_citations[item.task_name].append(item.citation_id)
        return task_citations

    @classmethod
    def _section_from_task(
        cls,
        title: str,
        task_name: str,
        task_citations: dict[str, list[str]],
        evidence_by_citation: dict[str, PaperMapEvidenceBlock],
    ) -> PaperMapProviderSection:
        citation_ids = task_citations.get(task_name, [])[:2]
        if not citation_ids:
            return PaperMapProviderSection(
                title=title,
                summary=PAPER_MAP_INSUFFICIENT_TEXT,
                items=[],
                citation_ids=[],
            )

        primary_block = evidence_by_citation[citation_ids[0]]
        summary_prefix = {
            "overview": "基于证据，这篇论文可以概括为：",
            "research_problem": "基于证据，论文试图解决的问题是：",
            "contributions": "基于证据，论文的核心贡献包括：",
            "method_pipeline": "基于证据，方法流程可以概括为：",
            "experiments": "基于证据，实验与结论主要表明：",
            "limitations": "基于证据，论文呈现出的局限或不确定点包括：",
            "reading_path": "基于证据，建议优先阅读：",
        }.get(task_name, "基于证据，本部分主要说明：")
        summary = f"{summary_prefix}{cls._preview(primary_block.text)} {citation_ids[0]}"
        items = [
            PaperMapProviderSectionItem(
                text=f"可结合这段证据阅读：{cls._preview(evidence_by_citation[citation_id].text)} {citation_id}",
                citation_ids=[citation_id],
            )
            for citation_id in citation_ids
        ]
        return PaperMapProviderSection(
            title=title,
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
        evidence_blocks: list[PaperMapEvidenceBlock],
        retrieval_trace: list[PaperMapTraceInput],
        section_titles: dict[str, str],
    ) -> PaperMapProviderResult:
        del paper_id
        evidence_by_citation = {block.citation_id: block for block in evidence_blocks}
        task_citations = self._collect_task_citations(retrieval_trace)

        return PaperMapProviderResult(
            one_sentence_summary=self._section_from_task(
                section_titles["one_sentence_summary"],
                "overview",
                task_citations,
                evidence_by_citation,
            ),
            research_problem=self._section_from_task(
                section_titles["research_problem"],
                "research_problem",
                task_citations,
                evidence_by_citation,
            ),
            contributions=self._section_from_task(
                section_titles["contributions"],
                "contributions",
                task_citations,
                evidence_by_citation,
            ),
            method_pipeline=self._section_from_task(
                section_titles["method_pipeline"],
                "method_pipeline",
                task_citations,
                evidence_by_citation,
            ),
            experiments=self._section_from_task(
                section_titles["experiments"],
                "experiments",
                task_citations,
                evidence_by_citation,
            ),
            limitations=self._section_from_task(
                section_titles["limitations"],
                "limitations",
                task_citations,
                evidence_by_citation,
            ),
            suggested_reading_path=self._section_from_task(
                section_titles["suggested_reading_path"],
                "reading_path",
                task_citations,
                evidence_by_citation,
            ),
            key_terms=self._build_key_terms(evidence_blocks),
        )


class OpenAIPaperMapProvider:
    """OpenAI-backed provider for structured Paper Map generation."""

    def __init__(
        self,
        api_key: SecretStr | str | None,
        model_name: str,
        temperature: float,
        reasoning_effort: str,
    ) -> None:
        if isinstance(api_key, SecretStr):
            resolved_api_key = api_key.get_secret_value().strip()
        else:
            resolved_api_key = str(api_key or "").strip()

        if not resolved_api_key:
            raise PaperMapProviderConfigurationError(
                "OPENAI_API_KEY must be configured when PAPER_MAP_PROVIDER=openai.",
            )

        try:
            from openai import OpenAI
        except ImportError as exc:
            raise PaperMapProviderConfigurationError(
                "The openai package is required when PAPER_MAP_PROVIDER=openai.",
            ) from exc

        self.model_name = model_name
        self.temperature = temperature
        self.reasoning_effort = reasoning_effort
        self._client = OpenAI(api_key=resolved_api_key)

    def generate_map(
        self,
        *,
        paper_id: str,
        evidence_blocks: list[PaperMapEvidenceBlock],
        retrieval_trace: list[PaperMapTraceInput],
        section_titles: dict[str, str],
    ) -> PaperMapProviderResult:
        system_prompt, user_prompt = build_paper_map_messages(
            paper_id=paper_id,
            evidence_blocks=evidence_blocks,
            retrieval_trace=retrieval_trace,
            section_titles=section_titles,
        )
        section_schema = {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "summary": {"type": "string"},
                "items": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "text": {"type": "string"},
                            "citation_ids": {
                                "type": "array",
                                "items": {"type": "string"},
                            },
                        },
                        "required": ["text", "citation_ids"],
                        "additionalProperties": False,
                    },
                },
                "citation_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                },
            },
            "required": ["title", "summary", "items", "citation_ids"],
            "additionalProperties": False,
        }
        schema = {
            "type": "object",
            "properties": {
                section_key: section_schema for section_key in PAPER_MAP_SECTION_KEYS
            }
            | {
                "key_terms": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "text": {"type": "string"},
                            "citation_ids": {
                                "type": "array",
                                "items": {"type": "string"},
                            },
                        },
                        "required": ["text", "citation_ids"],
                        "additionalProperties": False,
                    },
                }
            },
            "required": PAPER_MAP_SECTION_KEYS + ["key_terms"],
            "additionalProperties": False,
        }

        try:
            response = self._client.responses.create(
                model=self.model_name,
                temperature=self.temperature,
                reasoning={"effort": self.reasoning_effort},
                input=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                text={
                    "format": {
                        "type": "json_schema",
                        "name": "paperpilot_paper_map",
                        "schema": schema,
                        "strict": True,
                    }
                },
            )
        except Exception as exc:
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
                    "Confirm PAPER_MAP_MODEL and OpenAI model access.",
                ) from exc
            raise PaperMapProviderError(f"Paper Map provider call failed: {exc}") from exc

        try:
            payload = json.loads(response.output_text)
        except Exception as exc:
            raise PaperMapProviderError(
                "Paper Map provider returned invalid JSON output.",
            ) from exc

        return _provider_result_from_payload(payload)


def get_paper_map_provider(settings: Settings) -> PaperMapProvider:
    """Instantiate the configured Paper Map provider."""

    provider_name = settings.paper_map_provider.strip().lower()
    if provider_name == "mock":
        return MockPaperMapProvider()
    if provider_name == "openai":
        return OpenAIPaperMapProvider(
            api_key=settings.openai_api_key,
            model_name=settings.paper_map_model,
            temperature=settings.paper_map_temperature,
            reasoning_effort=settings.paper_map_reasoning_effort,
        )
    raise PaperMapProviderConfigurationError(
        f"Unsupported PAPER_MAP_PROVIDER value: {settings.paper_map_provider}",
    )
