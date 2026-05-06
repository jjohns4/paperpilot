"""Protected paper upload and listing routes."""

from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import require_beta_access_token
from app.core.config import Settings, get_settings
from app.db.session import get_db_session
from app.schemas.paper import PaperListResponse, PaperResponse, PaperUploadResponse
from app.services.paper_service import PaperService, PaperUploadValidationError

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
