"""Unit tests for Markdown export service."""

from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.services.markdown_export_service import (
    MarkdownExportService,
    MarkdownExportServiceError,
)


class _FakePaperRepository:
    def __init__(self, paper: SimpleNamespace | None) -> None:
        self.paper = paper

    def get_paper(self, _paper_id):
        return self.paper


class _FakeNoteRepository:
    def __init__(self, *, note: SimpleNamespace | None = None) -> None:
        self.note = note

    def get_by_paper_id(self, paper_id):
        if self.note and self.note.paper_id == paper_id:
            return self.note
        return None


class _FakePaperMapRepository:
    def __init__(self, *, paper_map: SimpleNamespace | None = None) -> None:
        self.paper_map = paper_map

    def get_by_paper_id(self, paper_id):
        if self.paper_map and self.paper_map.paper_id == paper_id:
            return self.paper_map
        return None


class _FakeQARepository:
    def __init__(self, *, interactions: list[SimpleNamespace] | None = None) -> None:
        self.interactions = interactions or []

    def list_by_paper_id(self, paper_id):
        return [i for i in self.interactions if i.paper_id == paper_id]


def _make_paper(paper_id, original_filename="test-paper.pdf"):
    return SimpleNamespace(
        id=paper_id,
        original_filename=original_filename,
    )


def _make_note(paper_id, content="# My reading notes"):
    return SimpleNamespace(
        paper_id=paper_id,
        content_markdown=content,
    )


def _make_paper_map(paper_id, *, status="generated"):
    return SimpleNamespace(
        paper_id=paper_id,
        status=status,
        map_json={
            "one_sentence_summary": {
                "title": "一句话总结",
                "summary": "This paper proposes a new method.",
                "items": [{"text": "Novel approach to X.", "citation_ids": ["[1]"]}],
                "citation_ids": ["[1]"],
            },
            "research_problem": {
                "title": "研究问题",
                "summary": "The main research problem is Y.",
                "items": [],
                "citation_ids": ["[1]"],
            },
            "contributions": {
                "title": "核心贡献",
                "summary": "Key contributions include Z.",
                "items": [],
                "citation_ids": ["[1]"],
            },
            "method_pipeline": {
                "title": "方法流程",
                "summary": "The method uses A.",
                "items": [],
                "citation_ids": [],
            },
            "experiments": {
                "title": "实验与结论",
                "summary": "Experiments show B.",
                "items": [],
                "citation_ids": [],
            },
            "limitations": {
                "title": "局限性与不确定点",
                "summary": "Limitations include C.",
                "items": [],
                "citation_ids": [],
            },
            "suggested_reading_path": {
                "title": "阅读建议",
                "summary": "Start with section D.",
                "items": [],
                "citation_ids": [],
            },
            "key_terms": [
                {"text": "Term1: definition", "citation_ids": ["[1]"]},
            ],
            "citations": [
                {
                    "citation_id": "[1]",
                    "chunk_id": str(uuid4()),
                    "chunk_index": 0,
                    "page_start": 3,
                    "page_end": 3,
                    "section": "Introduction",
                    "quote_preview": "Sample text...",
                },
            ],
            "retrieval_trace": [
                {
                    "task_name": "one_sentence_summary",
                    "query": "what is this paper about",
                    "vector_score": 0.95,
                    "lexical_score": 0.8,
                    "final_score": 0.9,
                },
            ],
        },
    )


def _make_qa_interaction(paper_id, question="What is X?", answer="X is Y."):
    return SimpleNamespace(
        paper_id=paper_id,
        question=question,
        answer=answer,
        status="answered",
        error_code=None,
        error_message=None,
        citations_json=[
            {
                "citation_id": "[1]",
                "page_start": 5,
                "page_end": 6,
                "page_label": "第 5-6 页",
                "section": "Methods",
                "quote_preview": "Evidence text...",
            },
        ],
        evidence_json=[
            {
                "citation_id": "[1]",
                "page_start": 5,
                "page_end": 6,
                "text": "Detailed evidence...",
            },
        ],
    )


def _build_service(
    *,
    paper=None,
    note=None,
    paper_map=None,
    interactions=None,
):
    return MarkdownExportService(
        session=SimpleNamespace(),
        settings=SimpleNamespace(),
        paper_repository=_FakePaperRepository(paper),
        note_repository=_FakeNoteRepository(note=note),
        paper_map_repository=_FakePaperMapRepository(paper_map=paper_map),
        qa_repository=_FakeQARepository(interactions=interactions),
    )


def test_export_paper_not_found() -> None:
    service = _build_service(paper=None)

    with pytest.raises(MarkdownExportServiceError) as exc_info:
        service.export_markdown(uuid4())

    assert exc_info.value.code == "paper_not_found"
    assert exc_info.value.status_code == 404


def test_export_empty_paper_has_placeholders() -> None:
    paper_id = uuid4()
    service = _build_service(paper=_make_paper(paper_id))

    content, filename = service.export_markdown(paper_id)

    assert "# 论文阅读笔记" in content
    assert "test-paper.pdf" in content
    assert str(paper_id) in content
    assert "尚未生成论文地图。" in content
    assert "暂无问答记录。" in content
    assert "暂无手动笔记。" in content
    assert filename == "test-paper-notes.md"


def test_export_with_paper_map() -> None:
    paper_id = uuid4()
    service = _build_service(
        paper=_make_paper(paper_id),
        paper_map=_make_paper_map(paper_id),
    )

    content, _ = service.export_markdown(paper_id)

    assert "This paper proposes a new method." in content
    assert "Novel approach to X." in content
    assert "Term1: definition" in content
    assert "第 3 页" in content
    assert "尚未生成论文地图。" not in content


def test_export_with_failed_paper_map_shows_placeholder() -> None:
    paper_id = uuid4()
    service = _build_service(
        paper=_make_paper(paper_id),
        paper_map=_make_paper_map(paper_id, status="failed"),
    )

    content, _ = service.export_markdown(paper_id)

    assert "尚未生成论文地图。" in content


def test_export_with_qa_history() -> None:
    paper_id = uuid4()
    service = _build_service(
        paper=_make_paper(paper_id),
        interactions=[_make_qa_interaction(paper_id)],
    )

    content, _ = service.export_markdown(paper_id)

    assert "Q1: What is X?" in content
    assert "X is Y." in content
    assert "第 5-6 页" in content
    assert "暂无问答记录。" not in content


def test_export_with_notes() -> None:
    paper_id = uuid4()
    service = _build_service(
        paper=_make_paper(paper_id),
        note=_make_note(paper_id, "# Important findings\n\nKey point here."),
    )

    content, _ = service.export_markdown(paper_id)

    assert "# Important findings" in content
    assert "Key point here." in content
    assert "暂无手动笔记。" not in content


def test_export_does_not_contain_internal_fields() -> None:
    paper_id = uuid4()
    service = _build_service(
        paper=_make_paper(paper_id),
        paper_map=_make_paper_map(paper_id),
        interactions=[_make_qa_interaction(paper_id)],
    )

    content, _ = service.export_markdown(paper_id)

    assert "retrieval_trace" not in content
    assert "vector_score" not in content
    assert "lexical_score" not in content
    assert "final_score" not in content
    assert "chunk_id" not in content


def test_export_multi_paper_isolation() -> None:
    paper_a_id = uuid4()
    paper_b_id = uuid4()

    service_a = _build_service(
        paper=_make_paper(paper_a_id, "paper-a.pdf"),
        note=_make_note(paper_a_id, "Note for A"),
        interactions=[_make_qa_interaction(paper_a_id, "Q about A?", "A about A.")],
    )

    service_b = _build_service(
        paper=_make_paper(paper_b_id, "paper-b.pdf"),
        note=_make_note(paper_b_id, "Note for B"),
        interactions=[_make_qa_interaction(paper_b_id, "Q about B?", "A about B.")],
    )

    content_a, filename_a = service_a.export_markdown(paper_a_id)
    content_b, filename_b = service_b.export_markdown(paper_b_id)

    assert "paper-a.pdf" in content_a
    assert "Note for A" in content_a
    assert "Q about A?" in content_a
    assert "paper-b.pdf" not in content_a
    assert "Note for B" not in content_a

    assert "paper-b.pdf" in content_b
    assert "Note for B" in content_b
    assert "Q about B?" in content_b
    assert "paper-a.pdf" not in content_b
    assert "Note for A" not in content_b

    assert filename_a == "paper-a-notes.md"
    assert filename_b == "paper-b-notes.md"


def test_export_filename_sanitization() -> None:
    paper_id = uuid4()
    service = _build_service(
        paper=_make_paper(paper_id, "path/to/weird\\file.pdf"),
    )

    _, filename = service.export_markdown(paper_id)

    assert "/" not in filename
    assert "\\" not in filename
    assert filename.endswith("-notes.md")


def test_export_includes_disclaimer() -> None:
    paper_id = uuid4()
    service = _build_service(paper=_make_paper(paper_id))

    content, _ = service.export_markdown(paper_id)

    assert "引用与来源说明" in content
    assert "建议回到原文 PDF 复查" in content
