"""
PostgreSQL database connection and session lifecycle module.

TECHNICAL: Configures SQLAlchemy engine, session maker, declarative base,
and yields scoped DB sessions for FastAPI endpoints.

PLAIN ENGLISH: Manages PostgreSQL relational database connections.

Phase: 3 | Sprint: R2 | Author: Cursor
"""

from __future__ import annotations

import os
from collections.abc import Generator
from typing import Any

from dotenv import load_dotenv
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker

load_dotenv()

DATABASE_URL = os.getenv("POSTGRES_URL", os.getenv("DATABASE_URL", "postgresql://caissa:caissa@localhost:5432/caissaminds"))

Base = declarative_base()

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    pool_size=int(os.getenv("DB_POOL_SIZE", "5")),
    max_overflow=int(os.getenv("DB_MAX_OVERFLOW", "10")),
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """
    TECHNICAL: Yields a SQLAlchemy session and closes it after request completion.
    PLAIN ENGLISH: Gives each API request its own PostgreSQL database connection.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_postgres() -> None:
    """
    TECHNICAL: Creates SQLAlchemy tables from registered models if missing.
    PLAIN ENGLISH: Builds PostgreSQL tables when the application starts.
    """
    from backend.models import game as _game  # noqa: F401
    from backend.models import user as _user  # noqa: F401

    Base.metadata.create_all(bind=engine)


def configure_sqlite_for_tests(test_engine: Engine) -> None:
    """
    TECHNICAL: Enables foreign-key enforcement for in-memory SQLite test engines.
    PLAIN ENGLISH: Configures SQLite to enforce foreign keys like PostgreSQL in tests.
    """
    @event.listens_for(test_engine, "connect")
    def _set_sqlite_pragma(dbapi_connection: Any, _connection_record: Any) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()
