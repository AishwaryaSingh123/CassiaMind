"""
Auth endpoint tests for Sprint 9.

TECHNICAL: Exercises register, login, profile, refresh, and JWT decode paths
using FastAPI TestClient with in-memory SQLite.

PLAIN ENGLISH: Checks that sign-up, sign-in, profile lookup, and token refresh
behave correctly.

Phase: 3 | Sprint: 9 | Author: Cursor
"""

from __future__ import annotations

from jose import jwt

from backend.services.auth_service import JWT_ALGORITHM, JWT_SECRET


def _register(client, email: str = "player@example.com", username: str = "player1") -> dict:
    response = client.post(
        "/auth/register",
        json={
            "email": email,
            "username": username,
            "password": "securepass123",
        },
    )
    assert response.status_code == 201
    return response.json()


def test_register_creates_user_and_returns_jwt(client) -> None:
    """Happy path: registration returns access and refresh tokens."""
    payload = _register(client)

    assert payload["token_type"] == "bearer"
    assert payload["access_token"]
    assert payload["refresh_token"]

    decoded = jwt.decode(payload["access_token"], JWT_SECRET, algorithms=[JWT_ALGORITHM])
    assert decoded["type"] == "access"
    assert decoded["sub"]


def test_register_duplicate_email_returns_conflict(client) -> None:
    """Failure case: duplicate email is rejected."""
    _register(client, email="dup@example.com", username="dup_user")

    response = client.post(
        "/auth/register",
        json={
            "email": "dup@example.com",
            "username": "another_user",
            "password": "securepass123",
        },
    )

    assert response.status_code == 409
    assert "already registered" in response.json()["detail"].lower()


def test_login_returns_jwt_for_valid_credentials(client) -> None:
    """Happy path: login succeeds after registration."""
    _register(client, email="login@example.com", username="login_user")

    response = client.post(
        "/auth/login",
        json={"email": "login@example.com", "password": "securepass123"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["access_token"]
    assert body["refresh_token"]


def test_login_rejects_invalid_password(client) -> None:
    """Failure case: wrong password returns 401."""
    _register(client, email="badlogin@example.com", username="badlogin")

    response = client.post(
        "/auth/login",
        json={"email": "badlogin@example.com", "password": "wrongpassword"},
    )

    assert response.status_code == 401


def test_me_returns_profile_with_valid_access_token(client) -> None:
    """Happy path: /auth/me returns authenticated profile."""
    tokens = _register(client, email="me@example.com", username="me_user")

    response = client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )

    assert response.status_code == 200
    profile = response.json()
    assert profile["email"] == "me@example.com"
    assert profile["username"] == "me_user"
    assert profile["rating"] == 1200


def test_me_rejects_missing_token(client) -> None:
    """Failure case: missing Authorization header returns 401."""
    response = client.get("/auth/me")
    assert response.status_code == 401


def test_refresh_issues_new_token_pair(client) -> None:
    """Happy path: refresh token returns a new access token."""
    tokens = _register(client, email="refresh@example.com", username="refresh_user")

    response = client.post(
        "/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )

    assert response.status_code == 200
    refreshed = response.json()
    assert refreshed["access_token"]
    assert refreshed["refresh_token"]
    assert refreshed["access_token"] != tokens["access_token"]


def test_refresh_rejects_access_token(client) -> None:
    """Edge case: access token cannot be used as refresh token."""
    tokens = _register(client, email="edge@example.com", username="edge_user")

    response = client.post(
        "/auth/refresh",
        json={"refresh_token": tokens["access_token"]},
    )

    assert response.status_code == 401
