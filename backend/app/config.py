"""Application configuration loaded from environment variables."""

from functools import lru_cache

from pydantic import Field, SecretStr, field_validator, model_validator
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
        hide_input_in_errors=True,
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
    enable_demo_admin: bool | None = None
    initial_admin_email: str | None = None
    initial_admin_password: SecretStr | None = None

    @model_validator(mode="after")
    def configure_admin_access(self):
        """Keep public demo admin access off in production and validate bootstrap credentials."""
        production = self.environment.lower() in {"production", "prod"}
        if self.enable_demo_admin is None:
            self.enable_demo_admin = not production
        if bool(self.initial_admin_email) != bool(self.initial_admin_password):
            raise ValueError("INITIAL_ADMIN_EMAIL and INITIAL_ADMIN_PASSWORD must be set together")
        if self.initial_admin_email:
            self.initial_admin_email = self.initial_admin_email.strip().lower()
            if "@" not in self.initial_admin_email:
                raise ValueError("INITIAL_ADMIN_EMAIL must be a valid email address")
            if self.initial_admin_email == "demo-admin@zooverse.com":
                raise ValueError("INITIAL_ADMIN_EMAIL cannot use the public demo admin address")
            if len(self.initial_admin_password.get_secret_value()) < 12:
                raise ValueError("INITIAL_ADMIN_PASSWORD must contain at least 12 characters")
        if production and self.enable_demo_admin:
            raise ValueError("ENABLE_DEMO_ADMIN must be false in production")
        if production and self.jwt_secret_key.get_secret_value() == "local-development-only-change-this-secret-key":
            raise ValueError("JWT_SECRET_KEY must be changed in production")
        return self

    @field_validator("database_url")
    @classmethod
    def require_supported_database_url(cls, value: str, info) -> str:
        if value.startswith("postgresql://"):
            value = value.replace("postgresql://", "postgresql+psycopg://", 1)
        if not value.startswith(("postgresql+psycopg://", "postgresql://", "sqlite:///")):
            raise ValueError("DATABASE_URL must use PostgreSQL with psycopg or a local SQLite URL")
        if str(info.data.get("environment", "development")).lower() in {"production", "prod"} and value.startswith("sqlite:///"):
            raise ValueError("DATABASE_URL must use PostgreSQL in production")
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
