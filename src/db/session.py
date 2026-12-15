"""Engine/session factory. SQLite default; Postgres via DATABASE_URL."""
from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

from src.config import get_settings
from src.db.base import Base
import src.db.models  # noqa: F401  (register models on Base.metadata)


def make_engine(database_url: str | None = None):
    url = database_url or get_settings().database_url
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    return create_engine(url, connect_args=connect_args, future=True)


def make_session_factory(database_url: str | None = None):
    engine = make_engine(database_url)
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False), engine


def init_db(database_url: str | None = None):
    """Create tables if missing. Alembic migrations are the production path;
    this is a convenience for first run / tests."""
    _, engine = make_session_factory(database_url)
    Base.metadata.create_all(engine)
    return engine


def get_session(database_url: str | None = None) -> Session:
    factory, _ = make_session_factory(database_url)
    return factory()
