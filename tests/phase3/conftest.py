"""
Shared pytest fixtures for Phase 3 backend tests.

TECHNICAL: Uses in-memory SQLite for PostgreSQL models and overrides FastAPI
dependencies so auth tests run without external services.

PLAIN ENGLISH: Sets up a temporary test database and test server for auth checks.

Phase: 3 | Sprint: 9 | Author: Cursor
"""

from __future__ import annotations

import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.database import Base, configure_sqlite_for_tests, get_db
from backend.main import create_app

os.environ.setdefault("JWT_SECRET", "test-jwt-secret-key-for-phase3")
os.environ.setdefault("PREMIUM_MODE", "false")
os.environ.setdefault("SKIP_DB_STARTUP", "true")
os.environ.setdefault("SKIP_MONGO_STARTUP", "true")


@pytest.fixture()
def db_session():
    """
    TECHNICAL: Yields a SQLite session backed by in-memory engine with FK support.

    PLAIN ENGLISH: Gives each test a fresh temporary user database.

    Yields:
        SQLAlchemy session for test assertions.

    Phase: 3 | Sprint: 9 | Author: Cursor
    """
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    configure_sqlite_for_tests(engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(db_session):
    """
    TECHNICAL: Builds FastAPI TestClient with get_db overridden to test SQLite.

    PLAIN ENGLISH: Starts the API against the temporary test database.

    Args:
        db_session: Per-test SQLAlchemy session fixture.

    Yields:
        HTTP client for calling auth endpoints.

    Phase: 3 | Sprint: 9 | Author: Cursor
    """
    application = create_app()

    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    application.dependency_overrides[get_db] = override_get_db
    with TestClient(application) as test_client:
        yield test_client
    application.dependency_overrides.clear()
