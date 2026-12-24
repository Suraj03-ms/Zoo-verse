"""Initialize a new PostgreSQL database once, before deploying the API."""

from sqlalchemy import inspect

from app.config import settings
from app.database import Base, engine
from app.main import seed_demo_data


def initialize() -> None:
    if engine.dialect.name != "postgresql":
        raise SystemExit("Set DATABASE_URL to the new PostgreSQL database first.")
    if not settings.initial_admin_email or not settings.initial_admin_password:
        raise SystemExit("Set INITIAL_ADMIN_EMAIL and INITIAL_ADMIN_PASSWORD first.")
    try:
        existing = set(inspect(engine).get_table_names()) & set(Base.metadata.tables)
        if existing:
            raise SystemExit(
                "Zoo-Verse tables already exist. Initialization stopped to protect existing data."
            )
        Base.metadata.create_all(bind=engine)
        seed_demo_data()
    finally:
        engine.dispose()
    print("Zoo-Verse database initialized successfully.")


if __name__ == "__main__":
    initialize()
