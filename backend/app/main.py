"""FastAPI entrypoint for the PaperPilot backend foundation."""

from fastapi import FastAPI

from app.api.routes.health import router as health_router

app = FastAPI(title="PaperPilot API")
app.include_router(health_router, prefix="/api")
