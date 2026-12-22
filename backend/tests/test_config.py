"""Deployment configuration safety checks."""

import pytest
from pydantic import ValidationError

from app.config import Settings


def test_demo_admin_defaults_off_in_production():
    settings = Settings(
        environment="production",
        database_url="postgresql+psycopg://user:pass@localhost/db",
        jwt_secret_key="a-different-secret-that-is-long-enough-for-prod",
        cors_origins=[],
    )

    assert settings.enable_demo_admin is False


def test_production_rejects_sqlite_database():
    with pytest.raises(ValidationError, match="DATABASE_URL must use PostgreSQL in production"):
        Settings(
            environment="production",
            database_url="sqlite:///./zoo_verse.db",
            jwt_secret_key="a-different-secret-that-is-long-enough-for-prod",
            cors_origins=[],
        )
