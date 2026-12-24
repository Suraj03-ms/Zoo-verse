"""SQLAlchemy engine, declarative base, and request-scoped sessions."""

from collections.abc import Generator
import os

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import NullPool

from app.config import settings


class Base(DeclarativeBase):
    """Base class for all ORM models."""


_engine_options = {"pool_pre_ping": True}
if settings.database_url.startswith("sqlite:"):
    _engine_options["connect_args"] = {"check_same_thread": False}
elif os.getenv("VERCEL"):
    # Neon pooling handles reuse across function instances.
    _engine_options["poolclass"] = NullPool
    _engine_options["connect_args"] = {"prepare_threshold": None}
engine = create_engine(settings.database_url, **_engine_options)
if settings.database_url.startswith("sqlite:"):
    @event.listens_for(engine, "connect")
    def enable_sqlite_foreign_keys(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

SessionLocal = sessionmaker(bind=engine, class_=Session, autoflush=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    """Yield a database session and always close it after the request."""

    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
