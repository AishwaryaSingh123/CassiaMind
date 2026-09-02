"""
Authentication API routes.

TECHNICAL: Exposes register, login, profile, and refresh endpoints backed by
auth_service JWT helpers and indexed PostgreSQL user queries.

PLAIN ENGLISH: Provides the login and account endpoints the frontend uses to
sign up, sign in, and stay signed in.

Phase: 3 | Sprint: 9 | Author: Cursor
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.user import (
    TokenRefreshRequest,
    TokenResponse,
    User,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)
from backend.services.auth_service import (
    authenticate_user,
    create_token_pair,
    decode_token,
    get_current_user,
    get_user_by_email,
    hash_password,
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register_user(payload: UserRegisterRequest, db: Session = Depends(get_db)) -> TokenResponse:
    """
    TECHNICAL: Creates a user row with bcrypt hash and returns JWT pair.

    PLAIN ENGLISH: Signs up a new player and logs them in immediately.

    Args:
        payload: Registration email, username, and password.
        db: SQLAlchemy session.

    Returns:
        Access and refresh tokens for the new account.

    Phase: 3 | Sprint: 9 | Author: Cursor
    """
    if get_user_by_email(db, payload.email):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    user = User(
        email=payload.email.lower(),
        username=payload.username,
        hashed_password=hash_password(payload.password),
    )

    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email or username already registered",
        ) from exc

    db.refresh(user)
    return create_token_pair(user.id)


@router.post("/login", response_model=TokenResponse)
def login_user(payload: UserLoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    """
    TECHNICAL: Validates credentials against indexed email lookup and issues JWTs.

    PLAIN ENGLISH: Logs in a returning player when email and password match.

    Args:
        payload: Login email and password.
        db: SQLAlchemy session.

    Returns:
        Access and refresh tokens.

    Phase: 3 | Sprint: 9 | Author: Cursor
    """
    user = authenticate_user(db, payload.email.lower(), payload.password)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return create_token_pair(user.id)


@router.get("/me", response_model=UserResponse)
def read_current_user(current_user: User = Depends(get_current_user)) -> UserResponse:
    """
    TECHNICAL: Returns authenticated user profile from access token dependency.

    PLAIN ENGLISH: Shows the logged-in player's profile information.

    Args:
        current_user: User resolved from Bearer token.

    Returns:
        Public profile for the authenticated user.

    Phase: 3 | Sprint: 9 | Author: Cursor
    """
    return UserResponse.model_validate(current_user)


@router.post("/refresh", response_model=TokenResponse)
def refresh_access_token(payload: TokenRefreshRequest) -> TokenResponse:
    """
    TECHNICAL: Validates refresh JWT type=refresh and issues a fresh token pair.

    PLAIN ENGLISH: Gives the user new login tokens without re-entering password.

    Args:
        payload: Existing refresh token.

    Returns:
        New access and refresh tokens.

    Phase: 3 | Sprint: 9 | Author: Cursor
    """
    token_payload = decode_token(payload.refresh_token)
    if token_payload.type != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return create_token_pair(int(token_payload.sub))
