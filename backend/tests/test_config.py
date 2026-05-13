"""Unit tests for backend settings parsing."""

from pathlib import Path

import pytest
from pydantic import ValidationError
from pydantic import SecretStr

from app.core.config import ENV_FILE, PROJECT_ROOT, Settings
from app.core.outbound_proxy import OUTBOUND_PROXY_VALIDATION_MESSAGE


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


def test_settings_default_env_file_points_to_project_root() -> None:
    assert PROJECT_ROOT == ENV_FILE.parent
    assert Settings.model_config["env_file"] == str(ENV_FILE)


def test_settings_can_load_project_env_file_values(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for env_name in (
        "PAPERPILOT_ACCESS_TOKEN",
        "QA_PROVIDER",
        "PAPER_MAP_PROVIDER",
        "EMBEDDING_PROVIDER",
    ):
        monkeypatch.delenv(env_name, raising=False)

    env_file = tmp_path / ".env"
    env_file.write_text(
        "PAPERPILOT_ACCESS_TOKEN=test-token\n"
        "QA_PROVIDER=dashscope\n"
        "PAPER_MAP_PROVIDER=dashscope\n"
        "EMBEDDING_PROVIDER=dashscope\n"
        "QA_MODEL=qwen-plus\n"
        "PAPER_MAP_MODEL=qwen-plus\n"
        "EMBEDDING_MODEL=text-embedding-v4\n",
        encoding="utf-8",
    )

    settings = Settings(_env_file=env_file)

    assert settings.paperpilot_access_token is not None
    assert settings.paperpilot_access_token.get_secret_value() == "test-token"
    assert settings.qa_provider == "dashscope"
    assert settings.paper_map_provider == "dashscope"
    assert settings.embedding_provider == "dashscope"
    assert settings.qa_model == "qwen-plus"
    assert settings.paper_map_model == "qwen-plus"
    assert settings.embedding_model == "text-embedding-v4"


def test_environment_variables_override_env_file_values(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text(
        "QA_PROVIDER=mock\nPAPER_MAP_PROVIDER=mock\nEMBEDDING_PROVIDER=mock\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("QA_PROVIDER", "dashscope")
    monkeypatch.setenv("PAPER_MAP_PROVIDER", "dashscope")
    monkeypatch.setenv("EMBEDDING_PROVIDER", "dashscope")

    settings = Settings(_env_file=env_file)

    assert settings.qa_provider == "dashscope"
    assert settings.paper_map_provider == "dashscope"
    assert settings.embedding_provider == "dashscope"


def test_settings_reject_invalid_paper_map_provider() -> None:
    with pytest.raises(ValidationError) as exc_info:
        Settings(_env_file=None, paper_map_provider="invalid")

    assert "PAPER_MAP_PROVIDER must be 'mock', 'dashscope', or 'openai'." in str(
        exc_info.value
    )


def test_settings_reject_invalid_embedding_provider() -> None:
    with pytest.raises(ValidationError) as exc_info:
        Settings(_env_file=None, embedding_provider="invalid")

    assert "EMBEDDING_PROVIDER must be 'mock', 'dashscope', or 'openai'." in str(
        exc_info.value
    )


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


def test_settings_defaults_to_mock_providers_and_qwen_models(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for env_name in (
        "QA_PROVIDER",
        "PAPER_MAP_PROVIDER",
        "EMBEDDING_PROVIDER",
        "PAPERPILOT_ACCESS_TOKEN",
        "DASHSCOPE_API_KEY",
    ):
        monkeypatch.delenv(env_name, raising=False)

    settings = Settings(_env_file=None)

    assert settings.qa_provider == "mock"
    assert settings.paper_map_provider == "mock"
    assert settings.embedding_provider == "mock"
    assert settings.qa_model == "qwen-plus"
    assert settings.paper_map_model == "qwen-plus"
    assert settings.embedding_model == "text-embedding-v4"
    assert settings.dashscope_base_url == "https://dashscope.aliyuncs.com/compatible-mode/v1"
    assert settings.paperpilot_outbound_proxy is None
    assert settings.paperpilot_trust_env_proxy is False


def test_settings_accept_qa_model_alias_and_override() -> None:
    settings = Settings(_env_file=None, QA_MODEL="qwen-plus")

    assert settings.qa_model == "qwen-plus"


def test_settings_accept_http_outbound_proxy() -> None:
    settings = Settings(_env_file=None, paperpilot_outbound_proxy="http://127.0.0.1:7899")

    assert settings.paperpilot_outbound_proxy == "http://127.0.0.1:7899"


def test_settings_accept_https_outbound_proxy() -> None:
    settings = Settings(
        _env_file=None,
        paperpilot_outbound_proxy="https://proxy.example.com:8080",
    )

    assert settings.paperpilot_outbound_proxy == "https://proxy.example.com:8080"


def test_settings_reject_socks_outbound_proxy() -> None:
    with pytest.raises(ValidationError) as exc_info:
        Settings(_env_file=None, paperpilot_outbound_proxy="socks://127.0.0.1:7897")

    assert OUTBOUND_PROXY_VALIDATION_MESSAGE in str(exc_info.value)


def test_settings_reject_outbound_proxy_without_scheme() -> None:
    with pytest.raises(ValidationError) as exc_info:
        Settings(_env_file=None, paperpilot_outbound_proxy="127.0.0.1:7899")

    assert "PAPERPILOT_OUTBOUND_PROXY must include http:// or https:// scheme." in str(
        exc_info.value
    )
    assert OUTBOUND_PROXY_VALIDATION_MESSAGE in str(exc_info.value)
