"""Background parsing flow for turning uploaded PDFs into pages and chunks."""

from pathlib import Path
from uuid import UUID

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.paper import Paper
from app.models.paper_chunk import PaperChunk
from app.models.paper_page import PaperPage
from app.parsers.pdf_parser import PDFParserError, parse_pdf
from app.rag.chunking import build_page_aware_chunks
from app.repositories.paper_content_repository import PaperContentRepository
from app.repositories.paper_repository import PaperRepository


class ParsingService:
    """Service for background PDF parsing and persistence."""

    def __init__(self, session: Session, settings: Settings) -> None:
        self.session = session
        self.settings = settings
        self.paper_repository = PaperRepository(session)
        self.content_repository = PaperContentRepository(session)
        self.repo_root = Path(__file__).resolve().parents[3]

    def _resolve_storage_path(self, storage_path: str) -> Path:
        path = Path(storage_path)
        if path.is_absolute():
            return path
        return (self.repo_root / path).resolve()

    def _update_paper_status(
        self,
        paper_id: UUID,
        *,
        status: str,
        error_message: str | None,
    ) -> Paper | None:
        paper = self.paper_repository.get_paper(paper_id)
        if paper is None:
            return None
        paper.status = status
        paper.error_message = error_message
        return self.paper_repository.save(paper)

    def parse_paper(self, paper_id: UUID) -> Paper:
        """Parse an uploaded PDF into stored page and chunk records."""

        paper = self.paper_repository.get_paper(paper_id)
        if paper is None:
            raise ValueError(f"Paper {paper_id} was not found.")

        if paper.status != "parsing":
            paper.status = "parsing"
            paper.error_message = None
            paper = self.paper_repository.save(paper)

        try:
            parsed_document = parse_pdf(self._resolve_storage_path(paper.storage_path))
            chunk_drafts = build_page_aware_chunks(parsed_document.pages)

            pages = [
                PaperPage(
                    paper_id=paper.id,
                    page_number=page.page_number,
                    text=page.text,
                    char_count=page.char_count,
                )
                for page in parsed_document.pages
            ]
            chunks = [
                PaperChunk(
                    paper_id=paper.id,
                    page_start=chunk.page_start,
                    page_end=chunk.page_end,
                    chunk_index=chunk.chunk_index,
                    section=chunk.section,
                    text=chunk.text,
                    char_count=chunk.char_count,
                    token_estimate=chunk.token_estimate,
                    embedding_model=chunk.embedding_model,
                    parser_version=chunk.parser_version,
                )
                for chunk in chunk_drafts
            ]

            self.content_repository.delete_existing_content(paper.id)
            self.content_repository.bulk_create_pages(pages)
            self.content_repository.bulk_create_chunks(chunks)
            paper.status = "ready"
            paper.error_message = None
            paper.embedding_status = "not_started"
            paper.embedding_error_message = None
            paper.embedded_at = None
            self.session.add(paper)
            self.session.commit()
            self.session.refresh(paper)
            return paper
        except PDFParserError as exc:
            self.session.rollback()
            failed_paper = self._update_paper_status(
                paper.id,
                status="failed",
                error_message=str(exc),
            )
            if failed_paper is None:
                raise
            return failed_paper
        except SQLAlchemyError:
            self.session.rollback()
            try:
                self._update_paper_status(
                    paper.id,
                    status="failed",
                    error_message="Database operation failed while persisting parsed content.",
                )
            except SQLAlchemyError:
                self.session.rollback()
            raise
        except Exception as exc:
            self.session.rollback()
            failed_paper = self._update_paper_status(
                paper.id,
                status="failed",
                error_message=f"Unexpected parsing failure: {exc}",
            )
            if failed_paper is None:
                raise
            return failed_paper
