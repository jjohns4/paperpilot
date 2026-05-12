"""Business logic for protected paper upload handling and lifecycle actions."""

import shutil
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.paper import Paper
from app.models.paper_chunk import PaperChunk
from app.models.paper_page import PaperPage
from app.repositories.agent_task_repository import AgentTaskRepository
from app.repositories.paper_content_repository import PaperContentRepository
from app.repositories.paper_map_repository import PaperMapRepository
from app.repositories.paper_note_repository import PaperNoteRepository
from app.repositories.paper_qa_repository import PaperQARepository
from app.repositories.paper_repository import PaperRepository
from app.workers.queue import enqueue_parse_paper

ALLOWED_CONTENT_TYPES = {"application/pdf", "application/octet-stream"}
CHUNK_SIZE_BYTES = 1024 * 1024


class PaperUploadValidationError(ValueError):
    """Structured validation error for upload requests."""

    def __init__(self, code: str, message: str, status_code: int) -> None:
        super().__init__(message)
        self.code = code
        self.status_code = status_code


class PaperServiceError(ValueError):
    """Structured service error for paper lifecycle actions."""

    def __init__(self, code: str, message: str, status_code: int) -> None:
        super().__init__(message)
        self.code = code
        self.status_code = status_code


def validate_pdf_upload_metadata(filename: str | None, content_type: str | None) -> str:
    """Validate the filename and content type for a paper upload."""

    sanitized_name = Path(filename or "").name
    if not sanitized_name or not sanitized_name.lower().endswith(".pdf"):
        raise PaperUploadValidationError(
            "invalid_file_extension",
            "Only .pdf files are accepted.",
            status.HTTP_400_BAD_REQUEST,
        )

    if content_type not in ALLOWED_CONTENT_TYPES:
        raise PaperUploadValidationError(
            "invalid_content_type",
            "Only application/pdf or application/octet-stream uploads with a .pdf filename are accepted.",
            status.HTTP_400_BAD_REQUEST,
        )

    if content_type == "application/octet-stream" and not sanitized_name.lower().endswith(".pdf"):
        raise PaperUploadValidationError(
            "invalid_content_type",
            "application/octet-stream uploads must use a .pdf filename.",
            status.HTTP_400_BAD_REQUEST,
        )

    return sanitized_name


def validate_upload_size(file_size_bytes: int, upload_max_mb: int) -> None:
    """Enforce the configured maximum upload size."""

    max_size_bytes = upload_max_mb * 1024 * 1024
    if file_size_bytes > max_size_bytes:
        raise PaperUploadValidationError(
            "file_too_large",
            f"Upload exceeds the {upload_max_mb} MB limit.",
            status.HTTP_413_CONTENT_TOO_LARGE,
        )


def validate_non_empty_upload(file_size_bytes: int) -> None:
    """Reject empty uploads."""

    if file_size_bytes <= 0:
        raise PaperUploadValidationError(
            "empty_file",
            "Uploaded files must not be empty.",
            status.HTTP_400_BAD_REQUEST,
        )


class PaperService:
    """Service layer for protected paper uploads."""

    def __init__(self, session: Session, settings: Settings) -> None:
        self.session = session
        self.settings = settings
        self.repository = PaperRepository(session)
        self.content_repository = PaperContentRepository(session)
        self.paper_map_repository = PaperMapRepository(session)
        self.paper_note_repository = PaperNoteRepository(session)
        self.paper_qa_repository = PaperQARepository(session)
        self.agent_task_repository = AgentTaskRepository(session)
        self.backend_dir = Path(__file__).resolve().parents[2]
        self.repo_root = Path(__file__).resolve().parents[3]

    def _resolve_upload_root(self) -> Path:
        configured_path = Path(self.settings.upload_dir)
        if configured_path.is_absolute():
            return configured_path
        return (self.backend_dir / configured_path).resolve()

    def _storage_path_for_database(self, file_path: Path) -> str:
        try:
            return file_path.relative_to(self.repo_root).as_posix()
        except ValueError:
            return str(file_path)

    def _cleanup_partial_upload(self, file_path: Path, paper_dir: Path) -> None:
        if file_path.exists():
            file_path.unlink()
        if paper_dir.exists():
            try:
                paper_dir.rmdir()
            except OSError:
                # Leave non-empty directories alone so unexpected state remains inspectable.
                pass

    def _paper_storage_dir(self, paper_id: UUID) -> Path:
        upload_root = self._resolve_upload_root().resolve()
        paper_dir = (upload_root / str(paper_id)).resolve()
        paper_dir.relative_to(upload_root)
        return paper_dir

    def _cleanup_paper_storage(self, paper_id: UUID) -> None:
        """Best-effort cleanup for the uploaded paper directory."""

        try:
            paper_dir = self._paper_storage_dir(paper_id)
        except ValueError:
            return

        if not paper_dir.exists():
            return

        try:
            if paper_dir.is_dir():
                shutil.rmtree(paper_dir)
            else:
                paper_dir.unlink()
        except FileNotFoundError:
            return
        except OSError:
            # Keep deletion best-effort so a storage cleanup miss does not block DB deletion.
            return

    async def upload_paper(self, file: UploadFile) -> Paper:
        """Persist an uploaded PDF and create its initial paper record."""

        original_filename = validate_pdf_upload_metadata(file.filename, file.content_type)
        paper_id = uuid4()
        upload_root = self._resolve_upload_root()
        paper_dir = upload_root / str(paper_id)
        file_path = paper_dir / "original.pdf"
        total_bytes = 0

        paper_dir.mkdir(parents=True, exist_ok=True)

        try:
            await file.seek(0)
            with file_path.open("wb") as destination:
                while True:
                    chunk = await file.read(CHUNK_SIZE_BYTES)
                    if not chunk:
                        break
                    total_bytes += len(chunk)
                    validate_upload_size(total_bytes, self.settings.upload_max_mb)
                    destination.write(chunk)
            validate_non_empty_upload(total_bytes)
        except PaperUploadValidationError:
            self._cleanup_partial_upload(file_path, paper_dir)
            raise
        except Exception:
            self._cleanup_partial_upload(file_path, paper_dir)
            raise
        finally:
            await file.close()

        storage_path = self._storage_path_for_database(file_path)

        try:
            paper = self.repository.create_paper(
                paper_id=paper_id,
                original_filename=original_filename,
                stored_filename="original.pdf",
                storage_path=storage_path,
                content_type=file.content_type or "application/octet-stream",
                file_size_bytes=total_bytes,
                status="parsing",
            )
        except Exception:
            self._cleanup_partial_upload(file_path, paper_dir)
            raise

        try:
            enqueue_parse_paper(paper.id)
        except Exception:
            paper.status = "uploaded"
            paper.error_message = (
                "Parsing queue is unavailable. The paper was uploaded but not queued for parsing."
            )
            return self.repository.save(paper)

        return paper

    def get_paper(self, paper_id: UUID) -> Paper | None:
        """Fetch a single uploaded paper."""

        return self.repository.get_paper(paper_id)

    def get_paper_file_path(self, paper_id: UUID) -> Path | None:
        """Resolve the stored PDF path for a paper if it exists and is safe."""

        paper = self.repository.get_paper(paper_id)
        if paper is None:
            return None

        try:
            paper_dir = self._paper_storage_dir(paper_id)
        except ValueError:
            return None

        candidate_path = (paper_dir / paper.stored_filename).resolve()
        try:
            candidate_path.relative_to(paper_dir)
        except ValueError:
            return None

        if not candidate_path.is_file():
            return None

        return candidate_path

    def list_papers(self) -> list[Paper]:
        """List uploaded papers ordered by newest first."""

        return self.repository.list_papers()

    def list_pages(self, paper_id: UUID) -> list[PaperPage]:
        """List parsed pages for a paper."""

        return self.content_repository.list_pages_by_paper(paper_id)

    def list_chunks(self, paper_id: UUID) -> list[PaperChunk]:
        """List parsed chunks for a paper."""

        return self.content_repository.list_chunks_by_paper(paper_id)

    def delete_paper(self, paper_id: UUID) -> dict[str, object]:
        """Delete one paper, its related records, and its stored upload directory."""

        paper = self.repository.get_paper(paper_id)
        if paper is None:
            raise PaperServiceError(
                "paper_not_found",
                f"Paper {paper_id} was not found.",
                status.HTTP_404_NOT_FOUND,
            )

        try:
            self.agent_task_repository.delete_by_paper_id(paper_id)
            self.paper_map_repository.delete_by_paper_id(paper_id)
            self.paper_note_repository.delete_by_paper_id(paper_id)
            self.content_repository.delete_existing_content(paper_id)
            self.paper_qa_repository.delete_by_paper_id(paper_id)
            deleted = self.repository.delete_paper(paper_id)
            if not deleted:
                raise PaperServiceError(
                    "paper_not_found",
                    f"Paper {paper_id} was not found.",
                    status.HTTP_404_NOT_FOUND,
                )
            self.session.commit()
        except PaperServiceError:
            self.session.rollback()
            raise
        except Exception:
            self.session.rollback()
            raise

        self._cleanup_paper_storage(paper_id)
        return {
            "deleted": True,
            "paper_id": paper_id,
        }
