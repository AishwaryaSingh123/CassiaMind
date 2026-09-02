"""
Database connection management for PostgreSQL and MongoDB.

TECHNICAL: Provides SQLAlchemy engine/session factory for PostgreSQL and a
lazy MongoDB client via PyMongo. Indexes are created at startup for all
indexed query columns.

PLAIN ENGLISH: Opens connections to the app's two databases and makes sure
lookups stay fast by creating indexes on commonly searched fields.

Phase: 3 | Sprint: 9 | Author: Cursor
"""

from __future__ import annotations

import os
from collections.abc import Generator
from typing import Any

from dotenv import load_dotenv
from pymongo import ASCENDING, MongoClient
from pymongo.database import Database
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://caissa:caissa@localhost:5432/caissaminds")
MONGODB_URL = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
MONGODB_DB_NAME = os.getenv("MONGODB_DB_NAME", "caissaminds")

Base = declarative_base()

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    pool_size=int(os.getenv("DB_POOL_SIZE", "5")),
    max_overflow=int(os.getenv("DB_MAX_OVERFLOW", "10")),
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

_mongo_client: MongoClient | None = None


def get_db() -> Generator[Session, None, None]:
    """
    TECHNICAL: Yields a SQLAlchemy session and closes it after the request.

    PLAIN ENGLISH: Gives each API request its own database connection and
    closes it when the request finishes.

    Yields:
        SQLAlchemy session bound to PostgreSQL.

    Phase: 3 | Sprint: 9 | Author: Cursor
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_mongo_client() -> MongoClient:
    """
    TECHNICAL: Returns a singleton MongoClient, creating it on first use.

    PLAIN ENGLISH: Reuses one MongoDB connection instead of opening a new
    one for every request.

    Returns:
        Connected MongoClient instance.

    Phase: 3 | Sprint: 9 | Author: Cursor
    """
    global _mongo_client
    if _mongo_client is None:
        _mongo_client = MongoClient(MONGODB_URL)
    return _mongo_client


def get_mongo_db() -> Database:
    """
    TECHNICAL: Selects the configured MongoDB database from the shared client.

    PLAIN ENGLISH: Picks which MongoDB database CaissaMinds should use.

    Returns:
        MongoDB database handle.

    Phase: 3 | Sprint: 9 | Author: Cursor
    """
    return get_mongo_client()[MONGODB_DB_NAME]


def init_postgres() -> None:
    """
    TECHNICAL: Creates SQLAlchemy tables from registered models if missing.

    PLAIN ENGLISH: Builds PostgreSQL tables the first time the app starts.

    Phase: 3 | Sprint: 9 | Author: Cursor
    """
    # Import models so metadata is populated before create_all.
    from backend.models import game as _game  # noqa: F401
    from backend.models import user as _user  # noqa: F401

    Base.metadata.create_all(bind=engine)


def init_mongo_indexes() -> None:
    """
    TECHNICAL: Creates MongoDB indexes for room and session collections.

    PLAIN ENGLISH: Speeds up MongoDB lookups for rooms and chat sessions.

    Phase: 3 | Sprint: 9 | Author: Cursor
    """
    db = get_mongo_db()
    db.rooms.create_index([("room_id", ASCENDING)], unique=True, name="idx_rooms_room_id")
    db.rooms.create_index([("host_user_id", ASCENDING)], name="idx_rooms_host_user_id")
    db.chat_sessions.create_index([("room_id", ASCENDING)], name="idx_chat_sessions_room_id")
    db.telegram_sessions.create_index([("user_id", ASCENDING)], name="idx_telegram_sessions_user_id")


def configure_sqlite_for_tests(test_engine: Engine) -> None:
    """
    TECHNICAL: Enables foreign-key enforcement for in-memory SQLite engines.

    PLAIN ENGLISH: Makes SQLite behave more like PostgreSQL during tests.

    Args:
        test_engine: SQLAlchemy engine used by the test suite.

    Phase: 3 | Sprint: 9 | Author: Cursor
    """

    @event.listens_for(test_engine, "connect")
    def _set_sqlite_pragma(dbapi_connection: Any, _connection_record: Any) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()
