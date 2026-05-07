"""Prompt helpers for grounded QA over retrieved evidence."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.providers.qa_provider import QAEvidenceBlock


UNSUPPORTED_ANSWER_TEXT = "The paper does not provide enough evidence for that answer."


def build_qa_messages(
    question: str,
    evidence_blocks: list[QAEvidenceBlock],
) -> tuple[str, str]:
    """Build a simple evidence-grounded QA prompt."""

    system_prompt = (
        "You answer questions about an academic paper using only the provided evidence blocks. "
        "Do not use outside knowledge. "
        "Every supported answer must cite only the provided citation ids. "
        f"If the evidence is insufficient, reply with unsupported=true and answer exactly: {UNSUPPORTED_ANSWER_TEXT}"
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
        "Question:\n"
        f"{question}\n\n"
        "Evidence blocks:\n"
        f"{evidence_text}\n\n"
        "Return a JSON object with keys: answer, unsupported, citations."
    )

    return system_prompt, user_prompt
