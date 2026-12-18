"""Application configuration loaded from environment variables."""

from functools import lru_cache

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for the API.

    Environment variables take precedence over the development defaults. In
    deployed environments set ``DATABASE_URL`` and ``JWT_SECRET_KEY``.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "Zoo-Verse API"
    environment: str = "development"
    database_url: str = "sqlite:///./zoo_verse.db"
    jwt_secret_key: SecretStr = Field(
        default=SecretStr("local-development-only-change-this-secret-key")
    )
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = Field(default=60, gt=0, le=10080)
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])

    @field_validator("database_url")
    @classmethod
    def require_supported_database_url(cls, value: str) -> str:
        if value.startswith("postgresql://"):
            value = value.replace("postgresql://", "postgresql+psycopg://", 1)
        if not value.startswith(("postgresql+psycopg://", "postgresql://", "sqlite:///")):
            raise ValueError("DATABASE_URL must use PostgreSQL with psycopg or a local SQLite URL")
        return value

    @field_validator("jwt_secret_key")
    @classmethod
    def require_secure_production_secret(cls, value: SecretStr, info):
        environment = str(info.data.get("environment", "development")).lower()
        if environment in {"production", "prod"} and len(value.get_secret_value()) < 32:
            raise ValueError("JWT_SECRET_KEY must contain at least 32 characters in production")
        return value


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the process-wide cached settings object."""

    return Settings()


settings = get_settings()
