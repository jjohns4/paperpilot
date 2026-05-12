"""Prompt helpers and section specs for bounded reading agent tasks."""

from __future__ import annotations

from dataclasses import dataclass, field


AGENT_INSUFFICIENT_TEXT = "证据不足，无法给出可靠判断。"


@dataclass(frozen=True, slots=True)
class AgentSectionSpec:
    """Retrieval specification for one reading brief section."""

    section_key: str
    section_title: str
    query_templates: tuple[str, ...]
    recommended_evidence_count: int


@dataclass(frozen=True, slots=True)
class AgentEvidenceBlock:
    """One evidence block with citation provenance for the agent."""

    citation_id: str
    page_start: int
    page_end: int
    section_hint: str | None
    text: str


@dataclass(frozen=True, slots=True)
class AgentSectionBundle:
    """Section-level evidence bundle passed into the agent provider."""

    section_key: str
    section_title: str
    evidence_blocks: list[AgentEvidenceBlock] = field(default_factory=list)


def get_reading_brief_section_specs() -> tuple[AgentSectionSpec, ...]:
    """Return ordered section specs for the reading brief agent."""

    return (
        AgentSectionSpec(
            section_key="one_sentence_summary",
            section_title="一句话概括",
            query_templates=(
                "abstract introduction summary main idea overview",
                "paper overview conclusion contribution",
            ),
            recommended_evidence_count=2,
        ),
        AgentSectionSpec(
            section_key="research_problem",
            section_title="研究问题",
            query_templates=(
                "research problem motivation challenge gap",
                "why this paper problem statement background",
            ),
            recommended_evidence_count=3,
        ),
        AgentSectionSpec(
            section_key="contributions",
            section_title="核心贡献",
            query_templates=(
                "contributions novelty proposed method framework",
                "main contributions proposed approach what is new",
            ),
            recommended_evidence_count=3,
        ),
        AgentSectionSpec(
            section_key="method_pipeline",
            section_title="方法流程",
            query_templates=(
                "method architecture pipeline model design components",
                "approach algorithm workflow technical details steps",
            ),
            recommended_evidence_count=4,
        ),
        AgentSectionSpec(
            section_key="experiments",
            section_title="实验与结论",
            query_templates=(
                "experiments datasets metrics baselines results ablation",
                "experimental results comparison analysis evaluation",
            ),
            recommended_evidence_count=4,
        ),
        AgentSectionSpec(
            section_key="limitations",
            section_title="局限性与不确定点",
            query_templates=(
                "limitations failure cases weaknesses discussion",
                "future work open problems limitations uncertainty",
            ),
            recommended_evidence_count=2,
        ),
        AgentSectionSpec(
            section_key="presentation_order",
            section_title="组会讲解顺序建议",
            query_templates=(
                "abstract introduction method experiment conclusion structure",
                "paper structure overview sections organization",
            ),
            recommended_evidence_count=2,
        ),
    )


def _format_evidence_block(block: AgentEvidenceBlock) -> str:
    page_label = (
        f"第 {block.page_start} 页"
        if block.page_start == block.page_end
        else f"第 {block.page_start}-{block.page_end} 页"
    )
    section_text = block.section_hint or "未标注章节"
    return (
        f"{block.citation_id} | {page_label} | section: {section_text}\n"
        f"{block.text}"
    )


def build_reading_brief_messages(
    *,
    paper_id: str,
    section_bundles: list[AgentSectionBundle],
    existing_paper_map_summary: str | None = None,
    user_instruction: str | None = None,
) -> tuple[str, str]:
    """Build system and user prompts for reading brief generation."""

    all_citation_ids: list[str] = []
    for bundle in section_bundles:
        for block in bundle.evidence_blocks:
            if block.citation_id not in all_citation_ids:
                all_citation_ids.append(block.citation_id)
    citation_id_list = ", ".join(all_citation_ids) if all_citation_ids else "无"

    system_prompt = (
        "你是 PaperPilot 的中文论文精读 Agent。\n"
        "你不是闲聊助手。你的唯一任务是基于下面给出的证据片段，为一篇学术论文写一份中文 Markdown 精读简报。\n\n"
        "## 必须遵守的规则\n"
        "1. 只能使用下面给出的证据，不能使用外部知识，不能编造事实、页码、实验或结论。\n"
        "2. 每个关键判断必须带引用编号，格式为 [N]，N 必须来自给定的证据编号。\n"
        f"3. 本次可用的引用编号为：{citation_id_list}。不允许使用任何其他编号。\n"
        f"4. 如果某一部分证据不足，必须明确写出：{AGENT_INSUFFICIENT_TEXT}\n"
        "5. 输出必须为中文 Markdown，面向学术论文阅读者，简洁清楚。\n"
        "6. 不要暴露 chunk_id、score、provider、retrieval_trace_json 等技术字段。\n"
        "7. 不要复述大段英文原文，应翻译为中文并用自己的话概括。\n"
        "8. 输出必须严格按照下面的结构，不要增减章节。\n\n"
        "## 输出结构\n"
        "# 论文精读简报\n\n"
        "## 1. 一句话概括\n\n"
        "## 2. 研究问题\n\n"
        "## 3. 核心贡献\n\n"
        "## 4. 方法流程\n\n"
        "## 5. 实验与结论\n\n"
        "## 6. 局限性与不确定点\n\n"
        "## 7. 组会讲解顺序建议\n\n"
        "## 8. 值得继续追问的问题\n\n"
        "## 9. 引用来源\n"
        "列出本简报使用的所有引用编号及其页码和章节。"
    )

    section_blocks: list[str] = []
    for bundle in section_bundles:
        evidence_text = (
            "\n\n".join(
                _format_evidence_block(block)
                for block in bundle.evidence_blocks
            )
            if bundle.evidence_blocks
            else "（该部分暂无检索到的证据）"
        )
        section_blocks.append(
            f"### [{bundle.section_key}] {bundle.section_title}\n\n"
            f"可用证据：\n{evidence_text}"
        )

    paper_map_context = ""
    if existing_paper_map_summary:
        paper_map_context = (
            f"\n\n## 已有论文地图摘要（仅供参考，不作为证据）\n{existing_paper_map_summary}"
        )

    user_instruction_text = ""
    if user_instruction:
        user_instruction_text = f"\n\n## 用户额外要求\n{user_instruction}"

    user_prompt = (
        f"论文 ID：{paper_id}\n\n"
        "## 分区证据\n\n"
        f"{chr(10).join(section_blocks)}"
        f"{paper_map_context}"
        f"{user_instruction_text}\n\n"
        "请按照系统提示中的输出结构生成中文 Markdown 精读简报。"
    )

    return system_prompt, user_prompt
