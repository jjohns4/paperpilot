"""Shared API dependencies for protected backend routes."""

import hmac
from typing import Annotated

from fastapi import Header, HTTPException, status

from app.core.config import get_settings


def require_beta_access_token(
    access_token: Annotated[
        str | None,
        Header(alias="X-PaperPilot-Access-Token"),
    ] = None,
) -> None:
    """Fail closed unless the configured beta access token is provided."""

    settings = get_settings()
    configured_token = (
        settings.paperpilot_access_token.get_secret_value().strip()
        if settings.paperpilot_access_token is not None
        else ""
    )
    presented_token = (access_token or "").strip()

    if not configured_token:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "error": {
                    "code": "beta_access_not_configured",
                    "message": "PAPERPILOT_ACCESS_TOKEN is not configured for protected APIs.",
                }
            },
        )

    if not hmac.compare_digest(presented_token, configured_token):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "error": {
                    "code": "invalid_beta_access_token",
                    "message": "Missing or invalid X-PaperPilot-Access-Token header.",
                }
            },
        )
