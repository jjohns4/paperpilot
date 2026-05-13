"""Application settings for the PaperPilot backend foundation."""

from functools import lru_cache
from pathlib import Path

from pydantic import AliasChoices, Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.outbound_proxy import normalize_outbound_proxy

PROJECT_ROOT = Path(__file__).resolve().parents[3]
ENV_FILE = PROJECT_ROOT / ".env"


class Settings(BaseSettings):
    """Environment-backed settings with safe local development defaults."""

    model_config = SettingsConfigDict(
        env_prefix="",
        case_sensitive=False,
        extra="ignore",
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
    )

    app_env: str = "development"
    database_url: str = "postgresql+psycopg://paperpilot:paperpilot@localhost:5432/paperpilot"
    redis_url: str = "redis://localhost:6379/0"
    upload_dir: str = "../storage/uploads"
    cors_allowed_origins: list[str] = Field(
        default_factory=lambda: [
            "http://localhost:3000",
            "http://127.0.0.1:3000",
        ]
    )
    paperpilot_access_token: SecretStr | None = None
    upload_max_mb: int = 50
    dashscope_api_key: SecretStr | None = None
    dashscope_base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    openai_api_key: SecretStr | None = None
    paperpilot_outbound_proxy: str | None = None
    paperpilot_trust_env_proxy: bool = False
    embedding_provider: str = "mock"
    embedding_model: str = "text-embedding-v4"
    embedding_dimension: int = 1536
    embedding_batch_size: int = 32
    auto_embed_after_parse: bool = False
    retrieval_default_top_k: int = 5
    retrieval_max_top_k: int = 10
    retrieval_candidate_multiplier: int = 4
    retrieval_vector_weight: float = 0.65
    retrieval_lexical_weight: float = 0.35
    qa_provider: str = "mock"
    qa_max_context_chunks: int = 5
    qa_max_context_chars: int = 8000
    qa_model: str = Field(
        default="qwen-plus",
        validation_alias=AliasChoices("QA_MODEL", "QA_ANSWER_MODEL"),
    )
    qa_temperature: float = 0.0
    paper_map_provider: str = "mock"
    paper_map_model: str = "qwen-plus"
    paper_map_retrieval_mode: str = "hybrid"
    paper_map_top_k_per_query: int = 3
    paper_map_max_evidence_chunks: int = 12
    paper_map_max_context_chars: int = 12000
    paper_map_temperature: float = 0.0
    agent_provider: str = "mock"
    agent_model: str = "qwen-plus"
    agent_temperature: float = 0.0
    agent_top_k_per_query: int = 5
    agent_max_context_chars: int = 16000

    @field_validator("cors_allowed_origins", mode="before")
    @classmethod
    def parse_cors_allowed_origins(cls, value: object) -> object:
        """Allow direct string overrides while env files should use JSON arrays."""

        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @field_validator("paperpilot_outbound_proxy", mode="before")
    @classmethod
    def validate_paperpilot_outbound_proxy(cls, value: object) -> str | None:
        """Allow only explicit http/https outbound proxy URLs."""

        return normalize_outbound_proxy(value)

    @field_validator("embedding_dimension")
    @classmethod
    def validate_embedding_dimension(cls, value: int) -> int:
        """Keep Stage 3A embedding dimension aligned with the schema."""

        if value != 1536:
            raise ValueError(
                "Stage 3A database schema uses pgvector vector(1536); changing dimensions requires a migration/model update.",
            )
        return value

    @field_validator(
        "retrieval_default_top_k",
        "retrieval_max_top_k",
        "retrieval_candidate_multiplier",
        "qa_max_context_chunks",
        "qa_max_context_chars",
        "paper_map_top_k_per_query",
        "paper_map_max_evidence_chunks",
        "paper_map_max_context_chars",
        "agent_top_k_per_query",
        "agent_max_context_chars",
    )
    @classmethod
    def validate_positive_retrieval_ints(cls, value: int) -> int:
        """Require positive retrieval and QA sizing values."""

        if value <= 0:
            raise ValueError("Retrieval and QA sizing settings must be positive.")
        return value

    @field_validator("retrieval_vector_weight", "retrieval_lexical_weight")
    @classmethod
    def validate_non_negative_retrieval_weights(cls, value: float) -> float:
        """Require non-negative retrieval weights."""

        if value < 0:
            raise ValueError("Retrieval weights must be non-negative.")
        return value

    @field_validator("qa_provider")
    @classmethod
    def validate_qa_provider(cls, value: str) -> str:
        """Require a supported QA provider."""

        normalized = value.strip().lower()
        if normalized not in {"mock", "dashscope", "openai"}:
            raise ValueError("QA_PROVIDER must be 'mock', 'dashscope', or 'openai'.")
        return normalized

    @field_validator("paper_map_provider")
    @classmethod
    def validate_paper_map_provider(cls, value: str) -> str:
        """Require a supported Paper Map provider."""

        normalized = value.strip().lower()
        if normalized not in {"mock", "dashscope", "openai"}:
            raise ValueError(
                "PAPER_MAP_PROVIDER must be 'mock', 'dashscope', or 'openai'."
            )
        return normalized

    @field_validator("agent_provider")
    @classmethod
    def validate_agent_provider(cls, value: str) -> str:
        """Require a supported agent provider."""

        normalized = value.strip().lower()
        if normalized not in {"mock", "dashscope", "openai"}:
            raise ValueError("AGENT_PROVIDER must be 'mock', 'dashscope', or 'openai'.")
        return normalized

    @field_validator("embedding_provider")
    @classmethod
    def validate_embedding_provider(cls, value: str) -> str:
        """Require a supported embedding provider."""

        normalized = value.strip().lower()
        if normalized not in {"mock", "dashscope", "openai"}:
            raise ValueError(
                "EMBEDDING_PROVIDER must be 'mock', 'dashscope', or 'openai'."
            )
        return normalized

    @field_validator("paper_map_retrieval_mode")
    @classmethod
    def validate_paper_map_retrieval_mode(cls, value: str) -> str:
        """Require a supported retrieval mode for bounded Paper Map generation."""

        normalized = value.strip().lower()
        if normalized not in {"hybrid", "vector", "lexical"}:
            raise ValueError(
                "PAPER_MAP_RETRIEVAL_MODE must be 'hybrid', 'vector', or 'lexical'.",
            )
        return normalized

    @field_validator("qa_temperature")
    @classmethod
    def validate_qa_temperature(cls, value: float) -> float:
        """Require a bounded QA temperature."""

        if not 0.0 <= value <= 1.0:
            raise ValueError("QA_TEMPERATURE must be between 0 and 1.")
        return value

    @field_validator("paper_map_temperature")
    @classmethod
    def validate_paper_map_temperature(cls, value: float) -> float:
        """Require a bounded Paper Map temperature."""

        if not 0.0 <= value <= 1.0:
            raise ValueError("PAPER_MAP_TEMPERATURE must be between 0 and 1.")
        return value

    @field_validator("agent_temperature")
    @classmethod
    def validate_agent_temperature(cls, value: float) -> float:
        """Require a bounded agent temperature."""

        if not 0.0 <= value <= 1.0:
            raise ValueError("AGENT_TEMPERATURE must be between 0 and 1.")
        return value

    @model_validator(mode="after")
    def validate_retrieval_settings(self) -> "Settings":
        """Validate retrieval settings that depend on multiple fields."""

        if self.retrieval_default_top_k > self.retrieval_max_top_k:
            raise ValueError(
                "RETRIEVAL_DEFAULT_TOP_K must be less than or equal to RETRIEVAL_MAX_TOP_K.",
            )

        if (self.retrieval_vector_weight + self.retrieval_lexical_weight) <= 0:
            raise ValueError(
                "RETRIEVAL_VECTOR_WEIGHT and RETRIEVAL_LEXICAL_WEIGHT must sum to more than 0.",
            )

        return self


@lru_cache
def get_settings() -> Settings:
    """Return a cached settings instance for future dependency injection."""
    return Settings()
