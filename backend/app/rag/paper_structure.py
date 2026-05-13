"""Deterministic section and content-quality heuristics for paper text."""

from __future__ import annotations

import re

ABSTRACT_SECTION = "Abstract"
INTRODUCTION_SECTION = "Introduction"
RELATED_WORK_SECTION = "Related Work"
METHOD_SECTION = "Method"
EXPERIMENTS_SECTION = "Experiments"
DISCUSSION_SECTION = "Discussion"
CONCLUSION_SECTION = "Conclusion"
LIMITATIONS_SECTION = "Limitations"
REFERENCES_SECTION = "References"
FRONT_MATTER_SECTION = "Front Matter"
ACKNOWLEDGMENTS_SECTION = "Acknowledgments"

LOW_VALUE_SECTIONS = {
    FRONT_MATTER_SECTION,
    ACKNOWLEDGMENTS_SECTION,
    REFERENCES_SECTION,
}

_SECTION_ALIASES: dict[str, str] = {
    "abstract": ABSTRACT_SECTION,
    "introduction": INTRODUCTION_SECTION,
    "related work": RELATED_WORK_SECTION,
    "background": RELATED_WORK_SECTION,
    "preliminaries": RELATED_WORK_SECTION,
    "preliminary": RELATED_WORK_SECTION,
    "method": METHOD_SECTION,
    "methods": METHOD_SECTION,
    "methodology": METHOD_SECTION,
    "approach": METHOD_SECTION,
    "approaches": METHOD_SECTION,
    "framework": METHOD_SECTION,
    "architecture": METHOD_SECTION,
    "implementation details": METHOD_SECTION,
    "experiments": EXPERIMENTS_SECTION,
    "experiment": EXPERIMENTS_SECTION,
    "experimental setup": EXPERIMENTS_SECTION,
    "experimental results": EXPERIMENTS_SECTION,
    "evaluation": EXPERIMENTS_SECTION,
    "results": EXPERIMENTS_SECTION,
    "ablation": EXPERIMENTS_SECTION,
    "discussion": DISCUSSION_SECTION,
    "conclusion": CONCLUSION_SECTION,
    "conclusions": CONCLUSION_SECTION,
    "limitations": LIMITATIONS_SECTION,
    "limitation": LIMITATIONS_SECTION,
    "future work": LIMITATIONS_SECTION,
    "references": REFERENCES_SECTION,
    "reference": REFERENCES_SECTION,
    "acknowledgment": ACKNOWLEDGMENTS_SECTION,
    "acknowledgments": ACKNOWLEDGMENTS_SECTION,
    "acknowledgement": ACKNOWLEDGMENTS_SECTION,
    "acknowledgements": ACKNOWLEDGMENTS_SECTION,
    "front matter": FRONT_MATTER_SECTION,
}

_NON_WORD_PATTERN = re.compile(r"[^a-z0-9]+")
_FRONT_MATTER_PATTERNS = (
    "corresponding author",
    "manuscript received",
    "date of publication",
    "date of current version",
    "this work was supported",
    "supported by",
    "grant ",
    "member, ieee",
    "senior member, ieee",
    "school of ",
    "department of ",
    "university",
    "institute of ",
    "short paper",
)
_METHOD_PATTERNS = (
    "we propose",
    "our framework",
    "our method",
    "architecture",
    "pipeline",
    "module",
    "stream",
    "detection head",
    "feature fusion",
)
_EXPERIMENT_PATTERNS = (
    "experimental results",
    "qualitative results",
    "quantitative results",
    "ablation",
    "baseline",
    "precision",
    "recall",
    "f1",
    "ap50",
    "fps",
    "table ",
    "fig.",
    "figure",
)
_INTRODUCTION_PATTERNS = (
    "remains challenging",
    "existing methods",
    "however",
    "in this paper",
    "motivation",
    "problem",
)
_LIMITATION_PATTERNS = (
    "limitation",
    "limitations",
    "future work",
    "we leave",
    "we did not",
    "we do not",
    "our method still",
    "our approach still",
)


def normalize_text_for_matching(text: str) -> str:
    """Return a lowercase whitespace-normalized string for rule matching."""

    return re.sub(r"\s+", " ", text.lower()).strip()


def canonicalize_section_label(section: str | None) -> str | None:
    """Map raw section labels into a small canonical set when possible."""

    if section is None:
        return None

    normalized = normalize_text_for_matching(section).rstrip(":")
    normalized = re.sub(r"^\d+(?:\.\d+)*\s+", "", normalized)
    normalized = normalized.replace("i. ", "").replace("ii. ", "").replace("iii. ", "")
    normalized = normalized.replace("iv. ", "").replace("v. ", "")
    return _SECTION_ALIASES.get(normalized, section.strip() or None)


def infer_semantic_section(
    text: str,
    *,
    section: str | None = None,
    page_number: int | None = None,
) -> str | None:
    """Infer a canonical semantic section from stored text and optional label."""

    canonical = canonicalize_section_label(section)

    normalized = normalize_text_for_matching(text[:1600])
    if not normalized:
        return canonical

    if page_number == 1 and looks_like_front_matter(text):
        text_candidate = FRONT_MATTER_SECTION
    elif normalized.startswith("abstract ") or normalized.startswith("abstract-") or "abstract—" in normalized:
        text_candidate = ABSTRACT_SECTION
    elif "references" in normalized[:120]:
        text_candidate = REFERENCES_SECTION
    elif any(token in normalized for token in ("acknowledgment", "acknowledgement")):
        text_candidate = ACKNOWLEDGMENTS_SECTION
    elif any(token in normalized for token in ("future work", "limitations", "limitation")):
        text_candidate = LIMITATIONS_SECTION
    elif any(token in normalized for token in ("conclusion", "in conclusion")):
        text_candidate = CONCLUSION_SECTION
    elif any(pattern in normalized for pattern in _EXPERIMENT_PATTERNS):
        text_candidate = EXPERIMENTS_SECTION
    elif any(pattern in normalized for pattern in _METHOD_PATTERNS):
        text_candidate = METHOD_SECTION
    elif "introduction" in normalized[:120] or any(
        pattern in normalized for pattern in _INTRODUCTION_PATTERNS
    ):
        text_candidate = INTRODUCTION_SECTION
    else:
        text_candidate = None

    if canonical in {None, ABSTRACT_SECTION, FRONT_MATTER_SECTION} and text_candidate is not None:
        return text_candidate
    if canonical is not None:
        return canonical
    return text_candidate


def looks_like_front_matter(text: str) -> bool:
    """Return whether a block looks like author/affiliation/grant front matter."""

    normalized = normalize_text_for_matching(text[:1600])
    if not normalized:
        return False

    if "abstract" in normalized[:240]:
        return False

    return any(pattern in normalized for pattern in _FRONT_MATTER_PATTERNS)


def is_low_value_evidence(section: str | None, text: str) -> bool:
    """Return whether a chunk should be strongly downweighted for evidence use."""

    semantic_section = infer_semantic_section(text, section=section)
    if semantic_section in LOW_VALUE_SECTIONS:
        return True

    normalized = normalize_text_for_matching(text[:1600])
    if any(pattern in normalized for pattern in _FRONT_MATTER_PATTERNS):
        return True
    if normalized.startswith("references "):
        return True
    return False


def has_direct_limitation_evidence(section: str | None, text: str) -> bool:
    """Return whether text directly supports a limitations-style conclusion."""

    semantic_section = infer_semantic_section(text, section=section)
    normalized = normalize_text_for_matching(text[:1800])
    if semantic_section in {LIMITATIONS_SECTION, DISCUSSION_SECTION, CONCLUSION_SECTION}:
        return any(pattern in normalized for pattern in _LIMITATION_PATTERNS) or semantic_section == LIMITATIONS_SECTION
    return any(pattern in normalized for pattern in _LIMITATION_PATTERNS)


def text_contains_any(text: str, phrases: tuple[str, ...]) -> bool:
    """Return whether normalized text contains any provided phrases."""

    normalized = normalize_text_for_matching(text)
    return any(phrase in normalized for phrase in phrases)


def normalized_heading_token(text: str) -> str:
    """Normalize a heading-like token for alias lookup."""

    normalized = normalize_text_for_matching(text).rstrip(":")
    normalized = re.sub(r"^(?:[ivxlcdm]+|\d+)(?:\.\d+)*[\.\s]+", "", normalized)
    normalized = _NON_WORD_PATTERN.sub(" ", normalized)
    return re.sub(r"\s+", " ", normalized).strip()
