"""FastAPI entrypoint for the PaperPilot backend foundation."""

from fastapi import FastAPI

from app.api.errors import register_error_handlers
from app.api.routes.health import router as health_router
from app.api.routes.papers import router as paper_router

app = FastAPI(title="PaperPilot API")
register_error_handlers(app)
app.include_router(health_router, prefix="/api")
app.include_router(paper_router, prefix="/api")
