"""Prompt helpers and section specs for bounded Paper Map generation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.providers.paper_map_provider import PaperMapEvidenceBlock


PAPER_MAP_INSUFFICIENT_TEXT = "这一部分暂未找到足够可靠证据。"
PAPER_MAP_SECTION_KEYS = [
    "one_sentence_summary",
    "research_problem",
    "contributions",
    "method_pipeline",
    "experiments",
    "limitations",
    "suggested_reading_path",
]


@dataclass(frozen=True, slots=True)
class PaperMapSectionSpec:
    """Specification for one Paper Map section."""

    section_key: str
    response_key: str
    section_title: str
    question: str
    query_templates: tuple[str, ...]
    recommended_evidence_count: int
    allow_insufficient: bool = True


@dataclass(frozen=True, slots=True)
class PaperMapSectionEvidenceBundle:
    """Section-level evidence bundle passed into the Paper Map provider."""

    section_key: str
    response_key: str
    section_title: str
    question: str
    query_family: tuple[str, ...]
    evidence_blocks: list["PaperMapEvidenceBlock"]
    recommended_evidence_count: int
    allow_insufficient: bool = True


def get_paper_map_section_specs() -> tuple[PaperMapSectionSpec, ...]:
    """Return the ordered Paper Map reading-structure specs."""

    return (
        PaperMapSectionSpec(
            section_key="one_sentence_summary",
            response_key="one_sentence_summary",
            section_title="一句话总结",
            question="这篇论文可以如何用一句话概括？",
            query_templates=(
                "abstract introduction summary main idea",
                "paper overview abstract conclusion",
            ),
            recommended_evidence_count=1,
        ),
        PaperMapSectionSpec(
            section_key="research_problem",
            response_key="research_problem",
            section_title="研究问题",
            question="这篇论文为什么要做，主要研究什么问题？",
            query_templates=(
                "research problem motivation challenge introduction",
                "problem statement motivation why this paper matters",
            ),
            recommended_evidence_count=2,
        ),
        PaperMapSectionSpec(
            section_key="core_contributions",
            response_key="contributions",
            section_title="核心贡献",
            question="作者提出了什么新的方法、框架或结论？",
            query_templates=(
                "contributions novelty proposed method main idea",
                "main contributions proposed approach novelty",
            ),
            recommended_evidence_count=2,
        ),
        PaperMapSectionSpec(
            section_key="method_pipeline",
            response_key="method_pipeline",
            section_title="方法流程",
            question="这篇论文的方法流程是怎样的？",
            query_templates=(
                "method framework architecture pipeline model components",
                "approach algorithm workflow method details",
            ),
            recommended_evidence_count=2,
        ),
        PaperMapSectionSpec(
            section_key="experiments_and_findings",
            response_key="experiments",
            section_title="实验与结论",
            question="实验如何验证方法有效，结果说明了什么？",
            query_templates=(
                "experiments datasets metrics baselines results ablation",
                "experimental results comparison analysis tables figures",
            ),
            recommended_evidence_count=2,
        ),
        PaperMapSectionSpec(
            section_key="limitations",
            response_key="limitations",
            section_title="局限性与不确定点",
            question="论文明确写了哪些局限、讨论或 future work？如果论文没有直接讨论，请明确写“论文未直接讨论这一部分”。",
            query_templates=(
                "limitations failure cases future work discussion",
                "limitations and future work discussion",
            ),
            recommended_evidence_count=1,
        ),
        PaperMapSectionSpec(
            section_key="reading_suggestions",
            response_key="suggested_reading_path",
            section_title="阅读建议",
            question="如果先读这篇论文，应该按什么顺序阅读？",
            query_templates=(
                "abstract method experiments conclusion figures tables",
                "how to read this paper reading path",
            ),
            recommended_evidence_count=1,
        ),
    )


def section_specs_by_key() -> dict[str, PaperMapSectionSpec]:
    """Return section specs indexed by section key."""

    return {spec.section_key: spec for spec in get_paper_map_section_specs()}


def _format_evidence_block(citation_id: str, evidence_block: "PaperMapEvidenceBlock") -> str:
    page_label = (
        f"第 {evidence_block.page_start} 页"
        if evidence_block.page_start == evidence_block.page_end
        else f"第 {evidence_block.page_start}-{evidence_block.page_end} 页"
    )
    section_text = evidence_block.section or "未标注章节"
    return (
        f"{citation_id} | {page_label} | section: {section_text}\n"
        f"{evidence_block.text}"
    )


def build_paper_map_messages(
    *,
    paper_id: str,
    section_bundles: list[PaperMapSectionEvidenceBundle],
) -> tuple[str, str]:
    """Build a bounded Paper Map generation prompt."""

    system_prompt = (
        "你是 PaperPilot 的中文论文阅读助手和论文地图生成器。"
        "你要基于分区证据为单篇学术论文生成中文阅读地图。"
        "只能使用给定证据，不能使用外部知识，不能编造事实、页码、章节或引用。"
        "每个 section 只能使用该 section 下提供的证据编号，不能混用其他 section 的 citation id。"
        "输出要面向论文阅读者，简洁、清楚、自然、可复查。"
        "每个 section 都必须返回结构化 JSON，且只使用 citation_ids 字段表达引用。"
        "不要依赖正文里的 [1] [2] 作为主要引用格式。"
        f"如果某一部分证据不足，content 或 key_points 必须明确写出：{PAPER_MAP_INSUFFICIENT_TEXT}"
    )

    spec_by_key = section_specs_by_key()
    section_blocks: list[str] = []
    for bundle in section_bundles:
        spec = spec_by_key.get(bundle.section_key)
        response_key = bundle.response_key
        query_family = " / ".join(bundle.query_family)
        evidence_text = (
            "\n".join(
                _format_evidence_block(block.citation_id, block)
                for block in bundle.evidence_blocks
            )
            if bundle.evidence_blocks
            else "（该 section 暂无足够证据）"
        )
        section_blocks.append(
            "\n".join(
                [
                    f"[{bundle.section_key}] {bundle.section_title}",
                    f"输出字段：{response_key}",
                    f"阅读目标：{bundle.question}",
                    f"检索意图：{query_family}",
                    "可用证据：",
                    evidence_text,
                ]
            )
        )
        if spec is None:
            continue

    section_map_lines = "\n".join(
        f"- {spec.section_key} -> {spec.response_key}：{spec.section_title}"
        for spec in spec_by_key.values()
    )

    user_prompt = (
        f"论文 ID：\n{paper_id}\n\n"
        "请按下面的 section 结构生成论文地图，每个 section 只能引用它自己的证据：\n"
        f"{section_map_lines}\n\n"
        "每个 section 都必须单独回答自己的问题，不要把不同 section 的证据混在一起。\n"
        "如果某个 section 的证据不足，必须在 content 或 key_points 中直接写："
        f"{PAPER_MAP_INSUFFICIENT_TEXT}\n"
        "不要复述大段英文原文，不要输出 provider、chunk、score、retrieval 等技术字段。\n\n"
        "分区证据：\n"
        f"{chr(10).join(section_blocks)}\n\n"
        "请返回 JSON 对象，包含以下 keys：\n"
        "one_sentence_summary, research_problem, contributions, method_pipeline, experiments, limitations, suggested_reading_path, key_terms.\n"
        "每个 section object 都必须包含：key, title, content, citation_ids, key_points。\n"
        "其中 key 必须等于当前 section key；content 是该 section 的主摘要；key_points 是列表。\n"
        "每个 key_point 都必须包含：text, citation_ids。\n"
        "key_terms 必须是 {text, citation_ids} 列表。\n"
        "请把输出写成中文阅读指引：一句话总结、研究问题、核心贡献、方法流程、实验与结论、局限性、阅读建议、关键术语。\n"
        "每个重要判断都要尽量把 citation id 放进 citation_ids 字段，而不是只写在正文里。\n"
        f"如果某一部分缺少证据，必须使用这句中文：{PAPER_MAP_INSUFFICIENT_TEXT}"
    )

    return system_prompt, user_prompt
