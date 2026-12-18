from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


# Resolve the project root independently of the terminal's working directory.
PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Central application configuration loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "Enterprise Knowledge Assistant"
    app_env: str = "development"
    debug: bool = True

    # API
    api_host: str = "127.0.0.1"
    api_port: int = 8000

    # Gemini
    google_api_key: SecretStr
    gemini_model: str = "gemini-2.5-flash"

    # Embeddings
    embedding_model: str = (
        "sentence-transformers/all-MiniLM-L6-v2"
    )
    
    # Retrieval
    retrieval_candidate_multiplier: int = Field(default=5, ge=1, le=50)

    # Storage
    vector_db_path: Path = Path("./vector_db")
    document_storage_path: Path = Path("./data/uploads")

    # Authentication
    jwt_secret_key: SecretStr
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 60

    # Logging
    log_level: str = "INFO"

    @field_validator(
        "vector_db_path",
        "document_storage_path",
        mode="before",
    )
    @classmethod
    def resolve_storage_paths(cls, value: str | Path) -> Path:
        """Resolve relative storage paths against the project root."""

        path = Path(value)

        if not path.is_absolute():
            path = PROJECT_ROOT / path

        return path.resolve()


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached application settings instance."""

    return Settings()


# Shared settings instance for application modules.
settings = get_settings()
