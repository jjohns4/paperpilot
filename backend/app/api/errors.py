"""Global API error handlers."""

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError


async def handle_database_error(
    request: Request, exc: SQLAlchemyError
) -> JSONResponse:
    """Hide raw database details behind a stable user-facing error."""

    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={
            "detail": {
                "error": {
                    "code": "database_unavailable",
                    "message": "Database operation failed. Please check service availability.",
                }
            }
        },
    )


def register_error_handlers(app: FastAPI) -> None:
    """Register global exception handlers for the API."""

    app.add_exception_handler(SQLAlchemyError, handle_database_error)
