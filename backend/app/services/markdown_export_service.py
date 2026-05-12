"""Read-only Markdown export for one paper's reading artefacts."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.paper import Paper
from app.models.paper_map import PaperMap
from app.models.paper_note import PaperNote
from app.models.paper_qa_interaction import PaperQAInteraction
from app.repositories.paper_map_repository import PaperMapRepository
from app.repositories.paper_note_repository import PaperNoteRepository
from app.repositories.paper_qa_repository import PaperQARepository
from app.repositories.paper_repository import PaperRepository


class MarkdownExportServiceError(ValueError):
    """Structured service error for Markdown export operations."""

    def __init__(self, code: str, message: str, status_code: int) -> None:
        super().__init__(message)
        self.code = code
        self.status_code = status_code


_PAPER_MAP_SECTION_KEYS = [
    ("one_sentence_summary", "一句话总结"),
    ("research_problem", "研究问题"),
    ("contributions", "核心贡献"),
    ("method_pipeline", "方法流程"),
    ("experiments", "实验与结论"),
    ("limitations", "局限性与不确定点"),
    ("suggested_reading_path", "阅读建议"),
]


def _page_label(page_start: int, page_end: int) -> str:
    if page_start == page_end:
        return f"第 {page_start} 页"
    return f"第 {page_start}-{page_end} 页"


class MarkdownExportService:
    """Assemble a downloadable Markdown reading note from persisted artefacts."""

    def __init__(
        self,
        session: Session,
        settings: Settings,
        *,
        paper_repository: PaperRepository | None = None,
        note_repository: PaperNoteRepository | None = None,
        paper_map_repository: PaperMapRepository | None = None,
        qa_repository: PaperQARepository | None = None,
    ) -> None:
        self.session = session
        self.settings = settings
        self.paper_repository = paper_repository or PaperRepository(session)
        self.note_repository = note_repository or PaperNoteRepository(session)
        self.paper_map_repository = paper_map_repository or PaperMapRepository(session)
        self.qa_repository = qa_repository or PaperQARepository(session)

    def _get_paper(self, paper_id: UUID) -> Paper:
        paper = self.paper_repository.get_paper(paper_id)
        if paper is None:
            raise MarkdownExportServiceError(
                "paper_not_found",
                f"Paper {paper_id} was not found.",
                404,
            )
        return paper

    @staticmethod
    def _render_paper_info(paper: Paper) -> str:
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        lines = [
            "## 论文信息\n",
            f"- 文件名：{paper.original_filename}",
            f"- Paper ID：{paper.id}",
            f"- 导出时间：{now}",
        ]
        return "\n".join(lines)

    @staticmethod
    def _render_map_section(section_data: dict[str, Any]) -> str:
        lines: list[str] = []
        title = section_data.get("title", "")
        summary = section_data.get("summary", "")
        items = section_data.get("items", [])

        if title:
            lines.append(f"### {title}\n")
        if summary:
            lines.append(summary)
        if items:
            lines.append("")
            for item in items:
                text = item.get("text", "") if isinstance(item, dict) else ""
                if text:
                    lines.append(f"- {text}")
        return "\n".join(lines)

    @staticmethod
    def _render_map_citations(citations: list[dict[str, Any]]) -> str:
        if not citations:
            return ""
        lines = ["\n### 引用来源\n"]
        for citation in citations:
            citation_id = citation.get("citation_id", "")
            page_start = citation.get("page_start", 0)
            page_end = citation.get("page_end", 0)
            label = _page_label(page_start, page_end)
            lines.append(f"- {citation_id} {label}")
        return "\n".join(lines)

    @staticmethod
    def _render_map_key_terms(key_terms: list[dict[str, Any]]) -> str:
        if not key_terms:
            return ""
        lines = ["\n### 关键术语\n"]
        for term in key_terms:
            text = term.get("text", "") if isinstance(term, dict) else ""
            if text:
                lines.append(f"- {text}")
        return "\n".join(lines)

    def _render_paper_map(self, paper_map: PaperMap | None) -> str:
        lines = ["## 论文地图\n"]

        if paper_map is None or paper_map.status == "failed":
            lines.append("尚未生成论文地图。")
            return "\n".join(lines)

        map_json = paper_map.map_json
        if not isinstance(map_json, dict):
            lines.append("尚未生成论文地图。")
            return "\n".join(lines)

        for key, fallback_title in _PAPER_MAP_SECTION_KEYS:
            section_data = map_json.get(key)
            if isinstance(section_data, dict):
                rendered = self._render_map_section(section_data)
                if rendered.strip():
                    lines.append(rendered)
                    lines.append("")

        key_terms = map_json.get("key_terms")
        if isinstance(key_terms, list):
            rendered = self._render_map_key_terms(key_terms)
            if rendered.strip():
                lines.append(rendered)
                lines.append("")

        citations = map_json.get("citations")
        if isinstance(citations, list):
            rendered = self._render_map_citations(citations)
            if rendered.strip():
                lines.append(rendered)

        return "\n".join(lines)

    @staticmethod
    def _render_qa_citations(citations_json: object) -> str:
        if not isinstance(citations_json, list) or not citations_json:
            return ""
        lines = ["引用来源："]
        for citation in citations_json:
            if not isinstance(citation, dict):
                continue
            citation_id = citation.get("citation_id", "")
            page_start = citation.get("page_start", 0)
            page_end = citation.get("page_end", 0)
            label = _page_label(page_start, page_end)
            lines.append(f"- {citation_id} {label}")
        return "\n".join(lines)

    def _render_qa_history(self, interactions: list[PaperQAInteraction]) -> str:
        lines = ["## 问答记录\n"]

        if not interactions:
            lines.append("暂无问答记录。")
            return "\n".join(lines)

        for idx, interaction in enumerate(interactions, start=1):
            lines.append(f"### Q{idx}: {interaction.question}\n")
            if interaction.status == "failed":
                lines.append(f"回答失败：{interaction.error_message or '未知错误'}")
            else:
                lines.append(f"回答：{interaction.answer}")

            citation_block = self._render_qa_citations(interaction.citations_json)
            if citation_block:
                lines.append("")
                lines.append(citation_block)
            lines.append("")

        return "\n".join(lines)

    @staticmethod
    def _render_notes(note: PaperNote | None) -> str:
        lines = ["## 我的笔记\n"]
        if note is None or not note.content_markdown.strip():
            lines.append("暂无手动笔记。")
        else:
            lines.append(note.content_markdown)
        return "\n".join(lines)

    @staticmethod
    def _render_disclaimer() -> str:
        return (
            "## 引用与来源说明\n\n"
            "本导出中的引用来自 PaperPilot 检索到的论文证据片段，建议回到原文 PDF 复查。"
        )

    def export_markdown(self, paper_id: UUID) -> tuple[str, str]:
        """Assemble and return (markdown_content, safe_filename) for one paper."""

        paper = self._get_paper(paper_id)
        paper_map = self.paper_map_repository.get_by_paper_id(paper_id)
        interactions = self.qa_repository.list_by_paper_id(paper_id)
        note = self.note_repository.get_by_paper_id(paper_id)

        sections = [
            "# 论文阅读笔记\n",
            self._render_paper_info(paper),
            "",
            self._render_paper_map(paper_map),
            "",
            self._render_qa_history(interactions),
            "",
            self._render_notes(note),
            "",
            self._render_disclaimer(),
        ]
        content = "\n".join(sections)

        base_name = paper.original_filename or "paper"
        if base_name.lower().endswith(".pdf"):
            base_name = base_name[:-4]
        safe_name = base_name.replace("/", "_").replace("\\", "_").replace("\x00", "")
        filename = f"{safe_name}-notes.md"

        return content, filename
