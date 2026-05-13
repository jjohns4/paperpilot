"""Print safe provider configuration for local smoke checks."""

from __future__ import annotations

import json
from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings


def _secret_present(secret: object) -> bool:
    secret_value_getter = getattr(secret, "get_secret_value", None)
    if callable(secret_value_getter):
        return bool(secret_value_getter().strip())
    return bool(str(secret or "").strip())


def main() -> None:
    get_settings.cache_clear()
    settings = get_settings()
    payload = {
        "qa_provider": settings.qa_provider,
        "paper_map_provider": settings.paper_map_provider,
        "embedding_provider": settings.embedding_provider,
        "qa_model": settings.qa_model,
        "paper_map_model": settings.paper_map_model,
        "embedding_model": settings.embedding_model,
        "embedding_dimension": settings.embedding_dimension,
        "dashscope_base_url": settings.dashscope_base_url,
        "dashscope_api_key_present": _secret_present(settings.dashscope_api_key),
        "paperpilot_outbound_proxy_configured": bool(settings.paperpilot_outbound_proxy),
        "paperpilot_trust_env_proxy": settings.paperpilot_trust_env_proxy,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
