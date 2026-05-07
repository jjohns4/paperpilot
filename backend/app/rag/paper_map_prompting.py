"""Prompt helpers for bounded Paper Map generation."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.providers.paper_map_provider import PaperMapEvidenceBlock, PaperMapTraceInput


PAPER_MAP_INSUFFICIENT_TEXT = "The paper does not provide enough evidence for this section."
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
        "You generate a structured Paper Map for one academic paper using only the supplied evidence blocks and retrieval trace. "
        "Do not use outside knowledge. "
        "Every factual statement should cite only the supplied citation ids when possible. "
        f"If a section is not supported, say exactly: {PAPER_MAP_INSUFFICIENT_TEXT} "
        "Do not invent page numbers, sections, or citations."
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
        f"Paper id:\n{paper_id}\n\n"
        "Required sections:\n"
        f"{section_lines}\n\n"
        "Evidence blocks:\n"
        f"{evidence_text}\n\n"
        "Retrieval trace:\n"
        f"{trace_text}\n\n"
        "Return a JSON object with keys:\n"
        "one_sentence_summary, research_problem, contributions, method_pipeline, experiments, limitations, suggested_reading_path, key_terms.\n"
        "Each section object must contain: title, summary, items, citation_ids.\n"
        "Each item must contain: text, citation_ids.\n"
        "key_terms must be a list of {text, citation_ids}.\n"
        f"If a section lacks support, use the exact sentence: {PAPER_MAP_INSUFFICIENT_TEXT}"
    )

    return system_prompt, user_prompt
