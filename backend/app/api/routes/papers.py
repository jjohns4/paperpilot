"""Protected paper upload and listing routes."""

from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import require_beta_access_token
from app.core.config import Settings, get_settings
from app.db.session import get_db_session
from app.schemas.paper import (
    QAAnswer,
    QARequest,
    PaperChunkResponse,
    PaperChunksResponse,
    PaperDeleteResponse,
    PaperListResponse,
    PaperPageResponse,
    PaperPagesResponse,
    PaperResponse,
    PaperUploadResponse,
    RetrievalRequest,
    RetrievalResponse,
)
from app.schemas.paper_map import PaperMapResponse
from app.services.embedding_service import EmbeddingService, EmbeddingServiceError
from app.services.paper_map_service import PaperMapService, PaperMapServiceError
from app.services.paper_service import (
    PaperService,
    PaperServiceError,
    PaperUploadValidationError,
)
from app.services.qa_service import QAService, QAServiceError
from app.services.retrieval_service import RetrievalService, RetrievalServiceError
from app.workers.queue import enqueue_embed_paper

router = APIRouter(
    prefix="/papers",
    tags=["papers"],
    dependencies=[Depends(require_beta_access_token)],
)


def _paper_not_found_error(paper_id: UUID) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail={
            "error": {
                "code": "paper_not_found",
                "message": f"Paper {paper_id} was not found.",
            }
        },
    )


def _paper_response(paper: object) -> PaperResponse:
    return PaperResponse.model_validate(paper)


def _paper_page_response(page: object) -> PaperPageResponse:
    return PaperPageResponse.model_validate(page)


def _paper_chunk_response(chunk: object) -> PaperChunkResponse:
    return PaperChunkResponse.model_validate(chunk)


def _paper_map_response(paper_map: object) -> PaperMapResponse:
    return PaperMapResponse.model_validate(paper_map)


@router.post(
    "/upload",
    response_model=PaperUploadResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_paper(
    file: UploadFile = File(...),
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> PaperUploadResponse:
    service = PaperService(session, settings)
    try:
        paper = await service.upload_paper(file)
    except PaperUploadValidationError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={
                "error": {
                    "code": exc.code,
                    "message": str(exc),
                }
            },
        ) from exc

    return PaperUploadResponse(paper=_paper_response(paper))


@router.get("", response_model=PaperListResponse)
def list_papers(
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> PaperListResponse:
    service = PaperService(session, settings)
    papers = service.list_papers()
    return PaperListResponse(papers=[_paper_response(paper) for paper in papers])


@router.get("/{paper_id}", response_model=PaperResponse)
def get_paper(
    paper_id: UUID,
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> PaperResponse:
    service = PaperService(session, settings)
    paper = service.get_paper(paper_id)
    if paper is None:
        raise _paper_not_found_error(paper_id)
    return _paper_response(paper)


@router.delete("/{paper_id}", response_model=PaperDeleteResponse)
def delete_paper(
    paper_id: UUID,
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> PaperDeleteResponse:
    service = PaperService(session, settings)
    try:
        deleted = service.delete_paper(paper_id)
    except PaperServiceError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={
                "error": {
                    "code": exc.code,
                    "message": str(exc),
                }
            },
        ) from exc

    return PaperDeleteResponse.model_validate(deleted)


@router.post(
    "/{paper_id}/embeddings",
    response_model=PaperResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def enqueue_paper_embeddings(
    paper_id: UUID,
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> PaperResponse:
    service = EmbeddingService(session, settings)
    try:
        paper = service.prepare_embedding_job(paper_id)
    except EmbeddingServiceError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={
                "error": {
                    "code": exc.code,
                    "message": str(exc),
                }
            },
        ) from exc

    try:
        enqueue_embed_paper(paper.id)
    except Exception as exc:
        failed_paper = service.mark_enqueue_failed(
            paper.id,
            "Embedding queue is unavailable. The paper was ready but was not queued for embedding.",
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "error": {
                    "code": "embedding_queue_unavailable",
                    "message": failed_paper.embedding_error_message
                    or "Embedding queue is unavailable.",
                }
            },
        ) from exc

    return _paper_response(paper)


@router.get("/{paper_id}/pages", response_model=PaperPagesResponse)
def list_paper_pages(
    paper_id: UUID,
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> PaperPagesResponse:
    service = PaperService(session, settings)
    paper = service.get_paper(paper_id)
    if paper is None:
        raise _paper_not_found_error(paper_id)
    pages = service.list_pages(paper_id)
    return PaperPagesResponse(pages=[_paper_page_response(page) for page in pages])


@router.get("/{paper_id}/chunks", response_model=PaperChunksResponse)
def list_paper_chunks(
    paper_id: UUID,
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> PaperChunksResponse:
    service = PaperService(session, settings)
    paper = service.get_paper(paper_id)
    if paper is None:
        raise _paper_not_found_error(paper_id)
    chunks = service.list_chunks(paper_id)
    return PaperChunksResponse(chunks=[_paper_chunk_response(chunk) for chunk in chunks])


@router.get("/{paper_id}/paper-map", response_model=PaperMapResponse)
def get_paper_map(
    paper_id: UUID,
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> PaperMapResponse:
    service = PaperMapService(session, settings)
    try:
        paper_map = service.get_paper_map(paper_id)
    except PaperMapServiceError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={
                "error": {
                    "code": exc.code,
                    "message": str(exc),
                }
            },
        ) from exc
    return _paper_map_response(paper_map)


@router.post(
    "/{paper_id}/paper-map/generate",
    response_model=PaperMapResponse,
)
def generate_paper_map(
    paper_id: UUID,
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> PaperMapResponse:
    service = PaperMapService(session, settings)
    try:
        paper_map = service.generate(paper_id)
    except PaperMapServiceError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={
                "error": {
                    "code": exc.code,
                    "message": str(exc),
                }
            },
        ) from exc
    return _paper_map_response(paper_map)


@router.post("/{paper_id}/retrieval/search", response_model=RetrievalResponse)
def search_paper_retrieval(
    paper_id: UUID,
    request: RetrievalRequest,
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> RetrievalResponse:
    service = RetrievalService(session, settings)
    try:
        return service.search(paper_id, request)
    except RetrievalServiceError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={
                "error": {
                    "code": exc.code,
                    "message": str(exc),
                }
            },
        ) from exc


@router.post("/{paper_id}/qa/ask", response_model=QAAnswer)
def ask_paper_question(
    paper_id: UUID,
    request: QARequest,
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> QAAnswer:
    service = QAService(session, settings)
    try:
        return service.ask_question(paper_id, request)
    except QAServiceError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={
                "error": {
                    "code": exc.code,
                    "message": str(exc),
                }
            },
        ) from exc
