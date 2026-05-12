"""Service layer for PaperPilot backend."""

from app.services.agent_task_service import AgentTaskService, AgentTaskServiceError
from app.services.embedding_service import EmbeddingService, EmbeddingServiceError
from app.services.markdown_export_service import (
    MarkdownExportService,
    MarkdownExportServiceError,
)
from app.services.note_service import NoteService, NoteServiceError
from app.services.parsing_service import ParsingService
from app.services.paper_map_service import PaperMapService, PaperMapServiceError
from app.services.paper_service import (
    PaperService,
    PaperUploadValidationError,
    validate_non_empty_upload,
    validate_pdf_upload_metadata,
    validate_upload_size,
)
from app.services.qa_history_service import QAHistoryService, QAHistoryServiceError
from app.services.qa_service import QAService, QAServiceError
from app.services.reading_agent_service import ReadingAgentService, ReadingAgentServiceError
from app.services.retrieval_service import RetrievalService, RetrievalServiceError

__all__ = [
    "AgentTaskService",
    "AgentTaskServiceError",
    "EmbeddingService",
    "EmbeddingServiceError",
    "MarkdownExportService",
    "MarkdownExportServiceError",
    "NoteService",
    "NoteServiceError",
    "ParsingService",
    "PaperMapService",
    "PaperMapServiceError",
    "PaperService",
    "PaperUploadValidationError",
    "validate_non_empty_upload",
    "validate_pdf_upload_metadata",
    "validate_upload_size",
    "QAHistoryService",
    "QAHistoryServiceError",
    "QAService",
    "QAServiceError",
    "ReadingAgentService",
    "ReadingAgentServiceError",
    "RetrievalService",
    "RetrievalServiceError",
]
