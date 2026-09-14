"""
Database package initializer exposing PostgreSQL, MongoDB, and Redis interfaces.

TECHNICAL: Re-exports core database connections and helper functions from submodules.

PLAIN ENGLISH: Package index providing access to PostgreSQL, MongoDB, and Redis database connections.

Phase: 3 | Sprint: R2 | Author: Cursor
"""

from backend.database.mongodb import get_mongo_client, get_mongo_db, init_mongo_indexes
from backend.database.postgres import (
    Base,
    SessionLocal,
    configure_sqlite_for_tests,
    engine,
    get_db,
    init_postgres,
)
from backend.database.redis_client import get_redis_client

__all__ = [
    "Base",
    "engine",
    "SessionLocal",
    "get_db",
    "init_postgres",
    "configure_sqlite_for_tests",
    "get_mongo_client",
    "get_mongo_db",
    "init_mongo_indexes",
    "get_redis_client",
]
