"""Prompt helpers for bounded Paper Map generation."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.providers.paper_map_provider import PaperMapEvidenceBlock, PaperMapTraceInput


PAPER_MAP_INSUFFICIENT_TEXT = "论文中未找到足够证据支持这一部分。"
PAPER_MAP_SECTION_KEYS = [
    "one_sentence_summary",
    "research_problem",
    "contributions",
    "method_pipeline",
    "experiments",
    "limitations",
    "suggested_reading_path",
]


def build_paper_map_messages(
    *,
    paper_id: str,
    evidence_blocks: list[PaperMapEvidenceBlock],
    retrieval_trace: list[PaperMapTraceInput],
    section_titles: dict[str, str],
) -> tuple[str, str]:
    """Build a bounded Paper Map generation prompt."""

    system_prompt = (
        "你是 PaperPilot 的论文地图生成助手。"
        "你要基于提供的证据片段和检索轨迹，为单篇学术论文生成中文阅读指引。"
        "只能使用给定证据，不能使用外部知识，不能编造事实、页码、章节或引用。"
        "所有主要结论在有依据时都要只使用已提供的 citation id。"
        "输出要简洁、清楚、适合论文阅读。"
        f"如果某一部分证据不足，summary 或 item 必须明确写出：{PAPER_MAP_INSUFFICIENT_TEXT}"
    )

    evidence_lines: list[str] = []
    for block in evidence_blocks:
        section_text = block.section or "Unknown"
        evidence_lines.append(
            f"{block.citation_id} | chunk {block.chunk_index} | pages {block.page_start}-{block.page_end} | section: {section_text}\n"
            f"{block.text}"
        )

    trace_lines: list[str] = []
    for item in retrieval_trace:
        citation_id = item.citation_id or "not-selected"
        trace_lines.append(
            f"task={item.task_name} | query={item.query} | chunk={item.chunk_index} | rank={item.rank} | selected={item.selected_for_map} | citation={citation_id}"
        )

    section_lines = "\n".join(
        f"- {section_key}: {title}" for section_key, title in section_titles.items()
    )
    evidence_text = "\n\n".join(evidence_lines)
    trace_text = "\n".join(trace_lines)

    user_prompt = (
        f"论文 ID：\n{paper_id}\n\n"
        "必须生成的部分：\n"
        f"{section_lines}\n\n"
        "证据片段：\n"
        f"{evidence_text}\n\n"
        "检索轨迹：\n"
        f"{trace_text}\n\n"
        "请返回 JSON 对象，包含以下 keys：\n"
        "one_sentence_summary, research_problem, contributions, method_pipeline, experiments, limitations, suggested_reading_path, key_terms.\n"
        "每个 section object 都必须包含：title, summary, items, citation_ids。\n"
        "每个 item 都必须包含：text, citation_ids。\n"
        "key_terms 必须是 {text, citation_ids} 列表。\n"
        "请把输出写成中文阅读指引：一句话总结、研究问题、核心贡献、方法流程、实验与结论、局限性、阅读建议、关键术语。\n"
        f"如果某一部分缺少证据，必须使用这句中文：{PAPER_MAP_INSUFFICIENT_TEXT}"
    )

    return system_prompt, user_prompt
