"""Health check routes for backend foundation."""

from fastapi import APIRouter

router = APIRouter(prefix="/health", tags=["health"])


@router.get("")
def get_health() -> dict[str, str]:
    """Return a minimal health response for local checks."""
    return {
        "status": "ok",
        "service": "paperpilot-backend",
    }
