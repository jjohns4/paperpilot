"""QA provider abstraction for grounded answers over retrieved evidence."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Protocol

from pydantic import SecretStr

from app.core.config import Settings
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
            answer_parts.append(f"{preview} {block.citation_id}")

        return QAProviderResult(
            answer="Based on the retrieved evidence, " + " ".join(answer_parts),
            unsupported=False,
            cited_citation_ids=[block.citation_id for block in selected_blocks],
        )


class OpenAIQAProvider:
    """OpenAI-backed QA provider using the configured answer model."""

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
            raise QAProviderConfigurationError(
                "OPENAI_API_KEY must be configured when QA_PROVIDER=openai.",
            )

        try:
            from openai import OpenAI
        except ImportError as exc:
            raise QAProviderConfigurationError(
                "The openai package is required when QA_PROVIDER=openai.",
            ) from exc

        self.model_name = model_name
        self.temperature = temperature
        self.reasoning_effort = reasoning_effort
        self._client = OpenAI(api_key=resolved_api_key)

    def generate_answer(
        self,
        question: str,
        evidence_blocks: list[QAEvidenceBlock],
    ) -> QAProviderResult:
        system_prompt, user_prompt = build_qa_messages(question, evidence_blocks)
        schema = {
            "type": "object",
            "properties": {
                "answer": {"type": "string"},
                "unsupported": {"type": "boolean"},
                "citations": {
                    "type": "array",
                    "items": {"type": "string"},
                },
            },
            "required": ["answer", "unsupported", "citations"],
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
                        "name": "paperpilot_grounded_answer",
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
                raise QAProviderConfigurationError(
                    f"QA model '{self.model_name}' is unavailable or not permitted. "
                    "Confirm QA_MODEL and OpenAI model access.",
                ) from exc
            raise QAProviderError(f"QA provider call failed: {exc}") from exc

        try:
            payload = json.loads(response.output_text)
        except Exception as exc:
            raise QAProviderError("QA provider returned invalid JSON output.") from exc

        answer = str(payload.get("answer", "")).strip()
        unsupported = bool(payload.get("unsupported", False))
        citations = payload.get("citations", [])
        if not isinstance(citations, list) or not all(isinstance(item, str) for item in citations):
            raise QAProviderError("QA provider returned invalid citation ids.")

        if unsupported:
            answer = UNSUPPORTED_ANSWER_TEXT

        if not answer:
            raise QAProviderError("QA provider returned an empty answer.")

        return QAProviderResult(
            answer=answer,
            unsupported=unsupported,
            cited_citation_ids=list(citations),
        )


def get_qa_provider(settings: Settings) -> QAProvider:
    """Instantiate the configured QA provider."""

    provider_name = settings.qa_provider.strip().lower()
    if provider_name == "mock":
        return MockQAProvider()
    if provider_name == "openai":
        return OpenAIQAProvider(
            api_key=settings.openai_api_key,
            model_name=settings.qa_model,
            temperature=settings.qa_temperature,
            reasoning_effort=settings.qa_reasoning_effort,
        )
    raise QAProviderConfigurationError(
        f"Unsupported QA_PROVIDER value: {settings.qa_provider}",
    )
