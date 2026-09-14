"""
Games router — game import, PGN upload, and game history endpoints.

TECHNICAL: FastAPI router for importing games from Chess.com/Lichess APIs,
uploading PGN text, and fetching user game history records.

PLAIN ENGLISH: Endpoints for importing past games, uploading PGN files, and getting game lists.

Phase: 3 | Sprint: R2 | Author: Cursor
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.game import Game, GameListResponse, GameSummaryResponse
from backend.models.user import User
from backend.services.auth_service import get_current_user
from backend.services.game_import_service import fetch_chesscom_games, fetch_lichess_games, save_imported_games
from backend.services.pgn_service import parse_pgn_moves

router = APIRouter(prefix="/games", tags=["games"])


class UploadPGNRequest(BaseModel):
    pgn: str


@router.post("/import/chesscom", response_model=list[GameSummaryResponse])
async def import_chesscom_endpoint(
    username: str,
    limit: int = 10,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Game]:
    """
    TECHNICAL: Imports games from Chess.com API for current user.
    PLAIN ENGLISH: Downloads recent games from Chess.com and saves them to your profile.
    """
    data = await fetch_chesscom_games(username, limit)
    return save_imported_games(db, current_user.id, "chesscom", data)


@router.post("/import/lichess", response_model=list[GameSummaryResponse])
async def import_lichess_endpoint(
    username: str,
    limit: int = 10,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Game]:
    """
    TECHNICAL: Imports games from Lichess API for current user.
    PLAIN ENGLISH: Downloads recent games from Lichess and saves them to your profile.
    """
    data = await fetch_lichess_games(username, limit)
    return save_imported_games(db, current_user.id, "lichess", data)


@router.post("/upload-pgn", response_model=GameSummaryResponse)
def upload_pgn_endpoint(
    payload: UploadPGNRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Game:
    """
    TECHNICAL: Parses uploaded PGN, verifies SAN notation, and saves Game record.
    PLAIN ENGLISH: Parses a uploaded PGN file and adds it to your account.
    """
    try:
        headers_dict, _, _ = parse_pgn_moves(payload.pgn)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    game = Game(
        user_id=current_user.id,
        platform="upload",
        external_id=headers_dict.get("Site"),
        pgn=payload.pgn,
        white_player=headers_dict.get("White"),
        black_player=headers_dict.get("Black"),
        result=headers_dict.get("Result"),
    )
    db.add(game)
    db.commit()
    db.refresh(game)
    return game


@router.get("/user/{user_id}", response_model=GameListResponse)
def get_user_games_endpoint(
    user_id: int,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """
    TECHNICAL: Fetches all games stored for specified user_id.
    PLAIN ENGLISH: Returns the list of games played or imported by a user.
    """
    games = db.query(Game).filter(Game.user_id == user_id).all()
    return {"games": games, "total": len(games)}


@router.get("/{game_id}", response_model=GameSummaryResponse)
def get_game_by_id_endpoint(
    game_id: int,
    db: Session = Depends(get_db),
) -> Game:
    """
    TECHNICAL: Retrieves single Game database row by primary key.
    PLAIN ENGLISH: Loads full details for one game using its ID.
    """
    game = db.query(Game).filter(Game.id == game_id).first()
    if not game:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Game not found")
    return game
