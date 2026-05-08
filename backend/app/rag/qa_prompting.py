"""Prompt helpers for grounded QA over retrieved evidence."""

from __future__ import annotations

from typing import TYPE_CHECKING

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
        "所有有依据的结论都必须只引用已提供的 citation id。"
        "最终 answer 必须使用简洁中文；引用标记保持 [1] 这类格式。"
        f"如果证据不足，返回 unsupported=true，并且 answer 必须严格等于：{UNSUPPORTED_ANSWER_TEXT}"
    )

    evidence_lines: list[str] = []
    for block in evidence_blocks:
        section_text = block.section or "Unknown"
        evidence_lines.append(
            f"{block.citation_id} | pages {block.page_start}-{block.page_end} | section: {section_text}\n"
            f"{block.text}"
        )
    evidence_text = "\n\n".join(evidence_lines)

    user_prompt = (
        "问题：\n"
        f"{question}\n\n"
        "证据片段：\n"
        f"{evidence_text}\n\n"
        "返回 JSON 对象，包含 answer、unsupported、citations 三个字段。"
    )

    return system_prompt, user_prompt
