"""Prompt helpers for grounded QA over retrieved evidence."""

from __future__ import annotations

from typing import TYPE_CHECKING

from app.rag.evidence_display import clean_section_label, format_page_label, normalize_evidence_text

if TYPE_CHECKING:
    from app.providers.qa_provider import QAEvidenceBlock


UNSUPPORTED_ANSWER_TEXT = "论文中未找到足够证据回答这个问题。"


def build_qa_messages(
    question: str,
    evidence_blocks: list[QAEvidenceBlock],
) -> tuple[str, str]:
    """Build a simple evidence-grounded QA prompt."""

    system_prompt = (
        "你是 PaperPilot 的论文阅读助手。"
        "你只能依据提供的证据片段回答论文问题，不能使用外部知识或自行补全。"
        "证据编号统一使用 [1]、[2]、[3] 这种格式。"
        "所有有依据的关键结论都必须在 answer 中紧跟对应证据编号标注，如 [1] 或 [1][2]。"
        "不能引用未提供的编号，也不能编造来源。"
        "最终 answer 必须使用简洁中文，不要写成长篇解释。"
        f"如果证据不足，返回 unsupported=true，并且 answer 必须严格等于：{UNSUPPORTED_ANSWER_TEXT}"
    )

    evidence_lines: list[str] = []
    for block in evidence_blocks:
        metadata_parts = [block.citation_id, format_page_label(block.page_start, block.page_end)]
        section_text = clean_section_label(block.section)
        if section_text:
            metadata_parts.append(f"章节：{section_text}")
        evidence_lines.append(" | ".join(metadata_parts) + f"\n{normalize_evidence_text(block.text)}")
    evidence_text = "\n\n".join(evidence_lines)

    user_prompt = (
        "问题：\n"
        f"{question}\n\n"
        "证据片段：\n"
        f"{evidence_text}\n\n"
        "返回 JSON 对象。"
        "必须包含 answer 和 unsupported。"
        "请优先返回 citation_ids 字段，内容为已使用的证据编号列表，例如 [\"[1]\", \"[2]\"] 或 [1, 2]。"
        "如果你输出 citations 字段而不是 citation_ids，系统也会尝试解析，但推荐使用 citation_ids。"
    )

    return system_prompt, user_prompt
