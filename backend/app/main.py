"""FastAPI entrypoint for the PaperPilot backend foundation."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.errors import register_error_handlers
from app.api.routes.health import router as health_router
from app.api.routes.papers import router as paper_router
from app.core.config import get_settings

settings = get_settings()
app = FastAPI(title="PaperPilot API")
register_error_handlers(app)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "X-PaperPilot-Access-Token"],
)
app.include_router(health_router, prefix="/api")
app.include_router(paper_router, prefix="/api")
