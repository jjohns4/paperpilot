"""Provider abstraction for bounded reading agent generation."""

from __future__ import annotations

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
from app.rag.agent_prompting import (
    AGENT_INSUFFICIENT_TEXT,
    AgentEvidenceBlock,
    AgentSectionBundle,
    build_reading_brief_messages,
)


_CITATION_PATTERN = re.compile(r"\[\d+\]")


@dataclass(frozen=True, slots=True)
class AgentProviderResult:
    """Result from an agent provider reading brief generation."""

    result_markdown: str
    citations_used: list[str]


class AgentProvider(Protocol):
    """Provider interface for bounded reading agent generation."""

    model_name: str

    def generate_reading_brief(
        self,
        *,
        paper_id: str,
        section_bundles: list[AgentSectionBundle],
        existing_paper_map_summary: str | None,
        user_instruction: str | None,
    ) -> AgentProviderResult:
        """Return a Markdown reading brief based only on the provided evidence."""


class AgentProviderConfigurationError(RuntimeError):
    """Raised when an agent provider is selected without valid config."""


class AgentProviderError(RuntimeError):
    """Raised when an agent provider call fails."""


def _extract_citations(text: str) -> list[str]:
    """Extract unique [N] citation markers from text in order of appearance."""

    seen: set[str] = set()
    result: list[str] = []
    for match in _CITATION_PATTERN.finditer(text):
        citation_id = match.group()
        if citation_id not in seen:
            seen.add(citation_id)
            result.append(citation_id)
    return result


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


class MockAgentProvider:
    """Deterministic offline agent provider for tests and local development."""

    def __init__(self) -> None:
        self.model_name = "mock-agent"

    @staticmethod
    def _preview(text: str, limit: int = 120) -> str:
        return " ".join(text.split())[:limit]

    def generate_reading_brief(
        self,
        *,
        paper_id: str,
        section_bundles: list[AgentSectionBundle],
        existing_paper_map_summary: str | None,
        user_instruction: str | None,
    ) -> AgentProviderResult:
        del paper_id

        all_blocks: list[AgentEvidenceBlock] = []
        for bundle in section_bundles:
            all_blocks.extend(bundle.evidence_blocks)

        if not all_blocks:
            return AgentProviderResult(
                result_markdown=(
                    "# 论文精读简报\n\n"
                    f"## 1. 一句话概括\n\n{AGENT_INSUFFICIENT_TEXT}\n\n"
                    f"## 2. 研究问题\n\n{AGENT_INSUFFICIENT_TEXT}\n\n"
                    f"## 3. 核心贡献\n\n{AGENT_INSUFFICIENT_TEXT}\n\n"
                    f"## 4. 方法流程\n\n{AGENT_INSUFFICIENT_TEXT}\n\n"
                    f"## 5. 实验与结论\n\n{AGENT_INSUFFICIENT_TEXT}\n\n"
                    f"## 6. 局限性与不确定点\n\n{AGENT_INSUFFICIENT_TEXT}\n\n"
                    f"## 7. 组会讲解顺序建议\n\n{AGENT_INSUFFICIENT_TEXT}\n\n"
                    f"## 8. 值得继续追问的问题\n\n{AGENT_INSUFFICIENT_TEXT}\n\n"
                    "## 9. 引用来源\n\n无可用引用。"
                ),
                citations_used=[],
            )

        section_lines: list[str] = []
        citations_used: list[str] = []

        section_map = {
            "one_sentence_summary": "1. 一句话概括",
            "research_problem": "2. 研究问题",
            "contributions": "3. 核心贡献",
            "method_pipeline": "4. 方法流程",
            "experiments": "5. 实验与结论",
            "limitations": "6. 局限性与不确定点",
            "presentation_order": "7. 组会讲解顺序建议",
        }

        for bundle in section_bundles:
            title = section_map.get(bundle.section_key, bundle.section_title)
            if bundle.evidence_blocks:
                block = bundle.evidence_blocks[0]
                preview = self._preview(block.text)
                section_lines.append(f"## {title}\n\n基于证据概括：{preview} {block.citation_id}")
                for b in bundle.evidence_blocks:
                    if b.citation_id not in citations_used:
                        citations_used.append(b.citation_id)
            else:
                section_lines.append(f"## {title}\n\n{AGENT_INSUFFICIENT_TEXT}")

        section_lines.append("## 8. 值得继续追问的问题\n\n基于已有证据，可以进一步追问方法细节和实验设置。")

        citation_lines = [
            f"- {cid}: 来自论文证据"
            for cid in citations_used
        ]
        section_lines.append(
            "## 9. 引用来源\n\n" + ("\n".join(citation_lines) if citation_lines else "无可用引用。")
        )

        paper_map_note = ""
        if existing_paper_map_summary:
            paper_map_note = "\n\n> 注：本简报参考了已有论文地图摘要。"

        instruction_note = ""
        if user_instruction:
            instruction_note = f"\n\n> 用户要求：{user_instruction}"

        result_markdown = (
            "# 论文精读简报\n\n"
            + "\n\n".join(section_lines)
            + paper_map_note
            + instruction_note
        )

        return AgentProviderResult(
            result_markdown=result_markdown,
            citations_used=citations_used,
        )


class _OpenAICompatibleAgentProvider:
    """Shared agent provider for OpenAI-compatible chat completion APIs."""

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
            raise AgentProviderConfigurationError(missing_key_message)

        try:
            from openai import OpenAI
        except ImportError as exc:
            raise AgentProviderConfigurationError(
                f"The openai package is required when AGENT_PROVIDER={provider_label}.",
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
            raise AgentProviderConfigurationError(str(exc)) from exc

        self.model_name = model_name
        self.temperature = temperature
        self.provider_label = provider_label
        self._client = OpenAI(**client_kwargs)

    def generate_reading_brief(
        self,
        *,
        paper_id: str,
        section_bundles: list[AgentSectionBundle],
        existing_paper_map_summary: str | None,
        user_instruction: str | None,
    ) -> AgentProviderResult:
        system_prompt, user_prompt = build_reading_brief_messages(
            paper_id=paper_id,
            section_bundles=section_bundles,
            existing_paper_map_summary=existing_paper_map_summary,
            user_instruction=user_instruction,
        )
        try:
            response = self._client.chat.completions.create(
                model=self.model_name,
                temperature=self.temperature,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            )
        except Exception as exc:
            if is_proxy_configuration_error(exc):
                raise AgentProviderConfigurationError(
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
                raise AgentProviderConfigurationError(
                    f"Agent model '{self.model_name}' is unavailable or not permitted. "
                    f"Confirm AGENT_MODEL and {self.provider_label.title()} model access.",
                ) from exc
            raise AgentProviderError(f"Agent provider call failed: {exc}") from exc

        result_markdown = _extract_message_content(response.choices[0].message.content)
        if not result_markdown.strip():
            raise AgentProviderError("Agent provider returned empty output.")

        citations_used = _extract_citations(result_markdown)

        return AgentProviderResult(
            result_markdown=result_markdown,
            citations_used=citations_used,
        )


class DashScopeAgentProvider(_OpenAICompatibleAgentProvider):
    """DashScope/Qwen-backed provider for reading agent generation."""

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
                "DASHSCOPE_API_KEY is required when AGENT_PROVIDER=dashscope."
            ),
            provider_label="dashscope",
            outbound_proxy=outbound_proxy,
            trust_env_proxy=trust_env_proxy,
        )


class OpenAIAgentProvider(_OpenAICompatibleAgentProvider):
    """Optional OpenAI agent compatibility provider."""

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
            missing_key_message="OPENAI_API_KEY must be configured when AGENT_PROVIDER=openai.",
            provider_label="openai",
            outbound_proxy=outbound_proxy,
            trust_env_proxy=trust_env_proxy,
        )


def get_agent_provider(settings: Settings) -> AgentProvider:
    """Instantiate the configured agent provider."""

    provider_name = settings.agent_provider.strip().lower()
    if provider_name == "mock":
        return MockAgentProvider()
    if provider_name == "dashscope":
        return DashScopeAgentProvider(
            api_key=settings.dashscope_api_key,
            base_url=settings.dashscope_base_url,
            model_name=settings.agent_model,
            temperature=settings.agent_temperature,
            outbound_proxy=settings.paperpilot_outbound_proxy,
            trust_env_proxy=settings.paperpilot_trust_env_proxy,
        )
    if provider_name == "openai":
        return OpenAIAgentProvider(
            api_key=settings.openai_api_key,
            model_name=settings.agent_model,
            temperature=settings.agent_temperature,
            outbound_proxy=settings.paperpilot_outbound_proxy,
            trust_env_proxy=settings.paperpilot_trust_env_proxy,
        )
    raise AgentProviderConfigurationError(
        f"Unsupported AGENT_PROVIDER value: {settings.agent_provider}",
    )
