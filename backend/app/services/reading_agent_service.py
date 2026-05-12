"""Multi-step execution engine for bounded reading agent tasks."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.providers.agent_provider import (
    AgentProvider,
    AgentProviderConfigurationError,
    AgentProviderError,
    AgentProviderResult,
    get_agent_provider,
)
from app.rag.agent_prompting import (
    AgentEvidenceBlock,
    AgentSectionBundle,
    AgentSectionSpec,
    get_reading_brief_section_specs,
)
from app.repositories.agent_task_repository import AgentTaskRepository
from app.repositories.paper_map_repository import PaperMapRepository
from app.repositories.paper_repository import PaperRepository
from app.schemas.paper import RetrievalRequest
from app.services.retrieval_service import RetrievalService, RetrievalServiceError


class ReadingAgentServiceError(ValueError):
    """Structured error for reading agent execution."""

    def __init__(self, code: str, message: str, status_code: int) -> None:
        super().__init__(message)
        self.code = code
        self.status_code = status_code


_CITATION_PATTERN = re.compile(r"\[\d+\]")


class ReadingAgentService:
    """Execute bounded reading agent tasks with retrieval, generation, and validation."""

    SECTION_SPECS: tuple[AgentSectionSpec, ...] = get_reading_brief_section_specs()

    def __init__(
        self,
        session: Session,
        settings: Settings,
        *,
        retrieval_service: RetrievalService | None = None,
        provider: AgentProvider | None = None,
        paper_repository: PaperRepository | None = None,
        paper_map_repository: PaperMapRepository | None = None,
        agent_task_repository: AgentTaskRepository | None = None,
    ) -> None:
        self.session = session
        self.settings = settings
        self.retrieval_service = retrieval_service or RetrievalService(session, settings)
        self.paper_repository = paper_repository or PaperRepository(session)
        self.paper_map_repository = paper_map_repository or PaperMapRepository(session)
        self.agent_task_repository = agent_task_repository or AgentTaskRepository(session)
        self._provider = provider

    def _get_provider(self) -> AgentProvider:
        if self._provider is None:
            self._provider = get_agent_provider(self.settings)
        return self._provider

    def _fail_task(
        self,
        task_id: UUID,
        error_code: str,
        error_message: str,
        *,
        steps_json: list[dict[str, Any]] | None = None,
        provider_name: str | None = None,
        model_name: str | None = None,
    ) -> None:
        self.agent_task_repository.update_status(
            task_id,
            "failed",
            error_message=f"{error_code}: {error_message}",
            completed_at=datetime.now(timezone.utc),
            steps_json=steps_json,
            provider=provider_name,
            model=model_name,
        )

    def _get_existing_paper_map_summary(self, paper_id: UUID) -> str | None:
        record = self.paper_map_repository.get_by_paper_id(paper_id)
        if record is None:
            return None
        if record.status != "generated":
            return None
        map_json = record.map_json
        if not isinstance(map_json, dict):
            return None
        summary_section = map_json.get("one_sentence_summary")
        if isinstance(summary_section, dict):
            summary_text = summary_section.get("summary", "")
            if summary_text:
                return str(summary_text)
        return None

    def _retrieve_section_evidence(
        self,
        paper_id: UUID,
        steps_trace: list[dict[str, Any]],
    ) -> tuple[list[AgentEvidenceBlock], dict[str, list[AgentEvidenceBlock]]]:
        """Retrieve evidence for each section using diverse queries."""

        global_seen_chunk_ids: set[UUID] = set()
        global_evidence: list[AgentEvidenceBlock] = []
        section_evidence: dict[str, list[AgentEvidenceBlock]] = {}
        total_chars = 0
        citation_counter = 0
        chunk_id_to_citation: dict[UUID, str] = {}

        for spec in self.SECTION_SPECS:
            section_blocks: list[AgentEvidenceBlock] = []
            section_step: dict[str, Any] = {
                "section": spec.section_key,
                "queries": [],
            }

            for query in spec.query_templates:
                query_step: dict[str, Any] = {"query": query, "chunks_found": 0, "chunks_used": 0}
                try:
                    response = self.retrieval_service.search(
                        paper_id,
                        RetrievalRequest(
                            query=query,
                            top_k=self.settings.agent_top_k_per_query,
                            mode="hybrid",
                        ),
                    )
                except RetrievalServiceError:
                    query_step["error"] = "retrieval_failed"
                    section_step["queries"].append(query_step)
                    continue

                query_step["chunks_found"] = len(response.chunks)
                used = 0

                for chunk in response.chunks:
                    if total_chars >= self.settings.agent_max_context_chars:
                        break
                    if len(section_blocks) >= spec.recommended_evidence_count:
                        break

                    if chunk.chunk_id in chunk_id_to_citation:
                        existing_citation = chunk_id_to_citation[chunk.chunk_id]
                        if not any(b.citation_id == existing_citation for b in section_blocks):
                            existing_block = next(
                                (b for b in global_evidence if b.citation_id == existing_citation),
                                None,
                            )
                            if existing_block:
                                section_blocks.append(existing_block)
                                used += 1
                        continue

                    if chunk.chunk_id in global_seen_chunk_ids:
                        continue

                    remaining = self.settings.agent_max_context_chars - total_chars
                    if remaining <= 0:
                        break
                    block_text = chunk.text[:remaining]
                    if not block_text:
                        continue

                    citation_counter += 1
                    citation_id = f"[{citation_counter}]"

                    block = AgentEvidenceBlock(
                        citation_id=citation_id,
                        page_start=chunk.page_start,
                        page_end=chunk.page_end,
                        section_hint=chunk.section,
                        text=block_text,
                    )
                    global_evidence.append(block)
                    global_seen_chunk_ids.add(chunk.chunk_id)
                    chunk_id_to_citation[chunk.chunk_id] = citation_id
                    section_blocks.append(block)
                    total_chars += len(block_text)
                    used += 1

                query_step["chunks_used"] = used
                section_step["queries"].append(query_step)

            section_evidence[spec.section_key] = section_blocks
            section_step["evidence_count"] = len(section_blocks)
            steps_trace.append(section_step)

        return global_evidence, section_evidence

    def _build_section_bundles(
        self,
        section_evidence: dict[str, list[AgentEvidenceBlock]],
    ) -> list[AgentSectionBundle]:
        bundles: list[AgentSectionBundle] = []
        for spec in self.SECTION_SPECS:
            bundles.append(
                AgentSectionBundle(
                    section_key=spec.section_key,
                    section_title=spec.section_title,
                    evidence_blocks=section_evidence.get(spec.section_key, []),
                )
            )
        return bundles

    @staticmethod
    def _build_citations_json(
        global_evidence: list[AgentEvidenceBlock],
        valid_citation_ids: set[str],
    ) -> list[dict[str, Any]]:
        return [
            {
                "citation_id": block.citation_id,
                "page_start": block.page_start,
                "page_end": block.page_end,
                "section_hint": block.section_hint,
                "quote_preview": block.text[:220],
            }
            for block in global_evidence
            if block.citation_id in valid_citation_ids
        ]

    def execute(self, task_id: UUID) -> None:
        """Run the bounded reading agent workflow for one task."""

        task = self.agent_task_repository.get_by_id(task_id)
        if task is None:
            return

        if task.status != "queued":
            return

        self.agent_task_repository.update_status(task_id, "running")

        steps_trace: list[dict[str, Any]] = []
        provider_name = self.settings.agent_provider
        model_name: str | None = None

        try:
            paper = self.paper_repository.get_paper(task.paper_id)
            if paper is None:
                self._fail_task(task_id, "paper_not_found", "论文不存在。", steps_json=steps_trace)
                return

            if paper.status != "ready":
                self._fail_task(task_id, "paper_not_ready_for_agent", "论文尚未完成解析。", steps_json=steps_trace)
                return

            if paper.embedding_status != "ready":
                self._fail_task(task_id, "paper_embedding_not_ready", "AI 检索尚未准备完成。", steps_json=steps_trace)
                return

            steps_trace.append({"step": "paper_validated", "paper_id": str(task.paper_id)})

            existing_paper_map_summary = self._get_existing_paper_map_summary(task.paper_id)
            steps_trace.append({
                "step": "paper_map_check",
                "has_paper_map": existing_paper_map_summary is not None,
            })

            global_evidence, section_evidence = self._retrieve_section_evidence(
                task.paper_id, steps_trace,
            )

            if not global_evidence:
                self._fail_task(
                    task_id,
                    "agent_no_evidence",
                    "未检索到可用证据，无法生成精读简报。",
                    steps_json=steps_trace,
                    provider_name=provider_name,
                )
                return

            steps_trace.append({
                "step": "evidence_assembled",
                "total_evidence_blocks": len(global_evidence),
            })

            section_bundles = self._build_section_bundles(section_evidence)

            provider = self._get_provider()
            model_name = provider.model_name

            try:
                result: AgentProviderResult = provider.generate_reading_brief(
                    paper_id=str(task.paper_id),
                    section_bundles=section_bundles,
                    existing_paper_map_summary=existing_paper_map_summary,
                    user_instruction=task.user_instruction,
                )
            except AgentProviderConfigurationError as exc:
                self._fail_task(
                    task_id,
                    "agent_provider_unavailable",
                    str(exc),
                    steps_json=steps_trace,
                    provider_name=provider_name,
                    model_name=model_name,
                )
                return
            except AgentProviderError as exc:
                self._fail_task(
                    task_id,
                    "agent_generation_failed",
                    str(exc),
                    steps_json=steps_trace,
                    provider_name=provider_name,
                    model_name=model_name,
                )
                return

            valid_citation_ids = {block.citation_id for block in global_evidence}
            used_in_output = set(_CITATION_PATTERN.findall(result.result_markdown))
            verified_citations = valid_citation_ids & used_in_output

            steps_trace.append({
                "step": "citation_validation",
                "valid_citation_count": len(valid_citation_ids),
                "used_in_output_count": len(used_in_output),
                "verified_count": len(verified_citations),
                "invalid_citations": sorted(used_in_output - valid_citation_ids),
            })

            if not verified_citations:
                self._fail_task(
                    task_id,
                    "agent_invalid_citations",
                    "模型输出中没有合法的引用编号。",
                    steps_json=steps_trace,
                    provider_name=provider_name,
                    model_name=model_name,
                )
                return

            citations_json = self._build_citations_json(global_evidence, verified_citations)

            self.agent_task_repository.update_status(
                task_id,
                "completed",
                result_markdown=result.result_markdown,
                citations_json=citations_json,
                steps_json=steps_trace,
                provider=provider_name,
                model=model_name,
                completed_at=datetime.now(timezone.utc),
            )

        except Exception as exc:
            self._fail_task(
                task_id,
                "agent_generation_failed",
                str(exc),
                steps_json=steps_trace,
                provider_name=provider_name,
                model_name=model_name,
            )
