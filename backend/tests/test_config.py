"""Unit tests for backend settings parsing."""

from pathlib import Path

from app.core.config import Settings


def test_settings_parse_json_array_cors_from_env_file(tmp_path: Path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text(
        'CORS_ALLOWED_ORIGINS=["http://localhost:3000","http://127.0.0.1:3000"]\n',
        encoding="utf-8",
    )

    settings = Settings(_env_file=env_file)

    assert settings.cors_allowed_origins == [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]
