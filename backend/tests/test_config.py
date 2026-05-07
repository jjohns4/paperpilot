"""Unit tests for backend settings parsing."""

from pathlib import Path

import pytest
from pydantic import ValidationError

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


def test_settings_reject_invalid_paper_map_provider() -> None:
    with pytest.raises(ValidationError) as exc_info:
        Settings(_env_file=None, paper_map_provider="invalid")

    assert "PAPER_MAP_PROVIDER must be 'mock' or 'openai'." in str(exc_info.value)


def test_settings_reject_invalid_paper_map_retrieval_mode() -> None:
    with pytest.raises(ValidationError) as exc_info:
        Settings(_env_file=None, paper_map_retrieval_mode="invalid")

    assert (
        "PAPER_MAP_RETRIEVAL_MODE must be 'hybrid', 'vector', or 'lexical'."
        in str(exc_info.value)
    )


def test_settings_reject_non_positive_paper_map_limits() -> None:
    with pytest.raises(ValidationError) as exc_info:
        Settings(_env_file=None, paper_map_top_k_per_query=0)

    assert "Retrieval and QA sizing settings must be positive." in str(exc_info.value)


def test_settings_defaults_to_cost_aware_mini_class_models() -> None:
    settings = Settings(_env_file=None)

    assert settings.qa_model == "gpt-5.4-mini"
    assert settings.paper_map_model == "gpt-5.4-mini"
    assert settings.openai_default_model == "gpt-5.4-mini"


def test_settings_accept_qa_model_alias_and_override() -> None:
    settings = Settings(_env_file=None, QA_MODEL="gpt-5.4-mini")

    assert settings.qa_model == "gpt-5.4-mini"


def test_settings_reject_invalid_reasoning_effort() -> None:
    with pytest.raises(ValidationError) as exc_info:
        Settings(_env_file=None, qa_reasoning_effort="invalid")

    assert (
        "Project-allowed reasoning effort values are 'low', 'medium', or 'high'."
        in str(exc_info.value)
    )
