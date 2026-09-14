"""
Authentication service — password hashing and JWT lifecycle.

TECHNICAL: Uses bcrypt via passlib for password hashing and HS256 JWTs via
python-jose. Access tokens expire quickly; refresh tokens carry type=refresh
and are validated before re-issuing access tokens.

PLAIN ENGLISH: Handles secure login by scrambling passwords and issuing
time-limited login tokens the frontend can send with each request.

Phase: 3 | Sprint: 9 | Author: Cursor
"""

from __future__ import annotations

import os
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.user import TokenPayload, TokenResponse, User, UserResponse

pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")
bearer_scheme = HTTPBearer(auto_error=False)

JWT_SECRET = os.getenv("JWT_SECRET") or os.getenv("SECRET_KEY") or "dev_secret_key_change_in_prod"
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
REFRESH_TOKEN_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))


def _require_jwt_secret() -> str:
    """
    TECHNICAL: Reads JWT_SECRET or SECRET_KEY from environment with a safe dev fallback.

    PLAIN ENGLISH: Ensures a secret signing key is available for token generation.

    Returns:
        JWT signing secret string.

    Phase: 3 | Sprint: 9 | Author: Cursor
    """
    return JWT_SECRET


def hash_password(plain_password: str) -> str:
    """
    TECHNICAL: Hashes a plaintext password with bcrypt and random salt.

    PLAIN ENGLISH: Converts a password into scrambled text that can be stored
    safely in the database.

    Args:
        plain_password: Raw password from registration form.

    Returns:
        Bcrypt password hash.

    Phase: 3 | Sprint: 9 | Author: Cursor
    """
    return pwd_context.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    TECHNICAL: Compares plaintext password against stored bcrypt hash.

    PLAIN ENGLISH: Checks whether the password someone typed matches the one
    on file without storing the raw password.

    Args:
        plain_password: Password supplied at login.
        hashed_password: Stored bcrypt hash.

    Returns:
        True when passwords match.

    Phase: 3 | Sprint: 9 | Author: Cursor
    """
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(user_id: int) -> str:
    """
    TECHNICAL: Builds a short-lived JWT with sub=user_id and type=access.

    PLAIN ENGLISH: Creates a temporary login pass the app accepts for API calls.

    Args:
        user_id: Primary key of authenticated user.

    Returns:
        Signed JWT access token.

    Phase: 3 | Sprint: 9 | Author: Cursor
    """
    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=ACCESS_TOKEN_MINUTES)
    payload = {
        "sub": str(user_id),
        "type": "access",
        "iat": now,
        "exp": expire,
        "jti": str(uuid.uuid4()),
    }
    return jwt.encode(payload, _require_jwt_secret(), algorithm=JWT_ALGORITHM)


def create_refresh_token(user_id: int) -> str:
    """
    TECHNICAL: Builds a longer-lived JWT with sub=user_id and type=refresh.

    PLAIN ENGLISH: Creates a renewal token used to get a fresh access token
    without typing the password again.

    Args:
        user_id: Primary key of authenticated user.

    Returns:
        Signed JWT refresh token.

    Phase: 3 | Sprint: 9 | Author: Cursor
    """
    now = datetime.now(timezone.utc)
    expire = now + timedelta(days=REFRESH_TOKEN_DAYS)
    payload = {
        "sub": str(user_id),
        "type": "refresh",
        "iat": now,
        "exp": expire,
    }
    return jwt.encode(payload, _require_jwt_secret(), algorithm=JWT_ALGORITHM)


def create_token_pair(user_id: int) -> TokenResponse:
    """
    TECHNICAL: Returns access and refresh tokens as a TokenResponse model.

    PLAIN ENGLISH: Hands back both tokens the frontend needs after login.

    Args:
        user_id: Primary key of authenticated user.

    Returns:
        Access and refresh token pair.

    Phase: 3 | Sprint: 9 | Author: Cursor
    """
    return TokenResponse(
        access_token=create_access_token(user_id),
        refresh_token=create_refresh_token(user_id),
    )


def decode_token(token: str) -> TokenPayload:
    """
    TECHNICAL: Validates JWT signature and expiry, returning typed claims.

    PLAIN ENGLISH: Checks whether a token is real, unexpired, and readable.

    Args:
        token: Encoded JWT string.

    Returns:
        Parsed token payload.

    Raises:
        HTTPException: When token is invalid or expired.

    Phase: 3 | Sprint: 9 | Author: Cursor
    """
    try:
        payload = jwt.decode(token, _require_jwt_secret(), algorithms=[JWT_ALGORITHM])
        return TokenPayload.model_validate(payload)
    except JWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


def get_user_by_email(db: Session, email: str) -> User | None:
    """
    TECHNICAL: Queries users table by indexed email column.

    PLAIN ENGLISH: Looks up an account using the email address.

    Args:
        db: SQLAlchemy session.
        email: Email address to search.

    Returns:
        User row if found, otherwise None.

    Phase: 3 | Sprint: 9 | Author: Cursor
    """
    return db.query(User).filter(User.email == email).first()


def get_user_by_id(db: Session, user_id: int) -> User | None:
    """
    TECHNICAL: Queries users table by primary key.

    PLAIN ENGLISH: Loads a user account from its numeric ID.

    Args:
        db: SQLAlchemy session.
        user_id: User primary key.

    Returns:
        User row if found, otherwise None.

    Phase: 3 | Sprint: 9 | Author: Cursor
    """
    return db.query(User).filter(User.id == user_id).first()


def authenticate_user(db: Session, email: str, password: str) -> User | None:
    """
    TECHNICAL: Loads user by email and verifies bcrypt password hash.

    PLAIN ENGLISH: Confirms email and password belong to a valid account.

    Args:
        db: SQLAlchemy session.
        email: Login email.
        password: Login password.

    Returns:
        Authenticated user or None when credentials fail.

    Phase: 3 | Sprint: 9 | Author: Cursor
    """
    user = get_user_by_email(db, email)
    if user is None or not verify_password(password, user.hashed_password):
        return None
    return user


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """
    TECHNICAL: FastAPI dependency that validates Bearer access token and loads user.

    PLAIN ENGLISH: Figures out who is logged in from the Authorization header.

    Args:
        credentials: Parsed Authorization header.
        db: SQLAlchemy session.

    Returns:
        Authenticated active user.

    Raises:
        HTTPException: When token missing, invalid, or user inactive.

    Phase: 3 | Sprint: 9 | Author: Cursor
    """
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = decode_token(credentials.credentials)
    if payload.type != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = get_user_by_id(db, int(payload.sub))
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def get_current_user_response(current_user: User = Depends(get_current_user)) -> UserResponse:
    """
    TECHNICAL: Converts authenticated SQLAlchemy user to Pydantic response model.

    PLAIN ENGLISH: Returns the logged-in user's public profile fields.

    Args:
        current_user: Authenticated user from dependency chain.

    Returns:
        Public user profile.

    Phase: 3 | Sprint: 9 | Author: Cursor
    """
    return UserResponse.model_validate(current_user)
