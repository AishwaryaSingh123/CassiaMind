"""Sparring Bot endpoint for CaissaMinds.

POST /api/v1/sparring/move

Accepts a FEN position and difficulty level; returns a human-like move from
the SparringBot engine adapter.  Every move is validated via
``chess.Board.is_legal()`` inside SparringBot.get_move() before being returned.

Rate limit: 30 requests/minute per IP (enforced via slowapi).
Access: Premium tier required.

Latency target: < 2 s for Stockfish depth-10 on standard hardware.
"""

from __future__ import annotations

import logging

import chess
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field, field_validator

from app.core.deps import get_optional_user
from app.core.feature_flags import require_tier
from app.core.rate_limit import limiter
from app.engine.sparring_bot import SparringBot
from app.models.pg.models import User

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/sparring", tags=["sparring"])


class SparringRequest(BaseModel):
    """Request body for the sparring-move endpoint."""

    fen: str = Field(..., description="Current board position in FEN notation.")
    difficulty: int = Field(
        default=1400,
        ge=600,
        le=2800,
        description="Desired bot strength in approximate Elo (600–2800).",
    )
    clock_remaining_ms: int = Field(
        default=300_000,
        ge=0,
        description="Bot's remaining clock time in milliseconds.",
    )
    user_blunder_rate: float = Field(
        default=0.05,
        ge=0.0,
        le=1.0,
        description="Player's historical blunder rate [0.0–1.0] for error injection.",
    )

    @field_validator("fen")
    @classmethod
    def validate_fen(cls, v: str) -> str:
        """Ensure the FEN is parseable by python-chess."""
        try:
            chess.Board(v)
        except ValueError as exc:
            raise ValueError(f"Invalid FEN: {exc}") from exc
        return v


class SparringResponse(BaseModel):
    """Response body for the sparring-move endpoint."""

    uci: str
    san: str
    think_time_ms: int
    skill_level: int
    is_injected_error: bool
    legal: bool = True  # always True — included for client-side assertion


@router.post("/move", response_model=SparringResponse)
@limiter.limit("30/minute")
async def get_sparring_move(
    request: Request,
    body: SparringRequest,
    current_user: User = Depends(get_optional_user),
    _tier: None = Depends(require_tier("sparring_bot")),
) -> SparringResponse:
    """Return the bot's next move for the given FEN position.

    The move is sampled from Stockfish's top-k candidates at a skill level
    corresponding to *difficulty* Elo, with optional human-error injection.
    Every move is guaranteed legal via ``chess.Board.is_legal()``.

    Rate limit: 30 requests/minute.
    """
    board = chess.Board(body.fen)
    if board.is_game_over():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The game is already over in the provided position.",
        )

    bot = SparringBot(
        target_elo=body.difficulty,
        top_k=3,
        blunder_rate=0.05,
        time_pressure_rate=0.20,
    )

    try:
        bot_move = bot.get_move(
            fen=body.fen,
            clock_remaining_ms=body.clock_remaining_ms,
            user_blunder_rate=body.user_blunder_rate,
        )
    except (ValueError, AssertionError) as exc:
        logger.error("SparringBot error for FEN=%s: %s", body.fen, exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Bot failed to produce a legal move: {exc}",
        ) from exc

    logger.info(
        "Sparring move: user=%s fen=%.20s uci=%s skill=%d injected=%s",
        current_user.id,
        body.fen,
        bot_move.uci,
        bot_move.skill_level,
        bot_move.is_injected_error,
    )

    return SparringResponse(
        uci=bot_move.uci,
        san=bot_move.san,
        think_time_ms=bot_move.think_time_ms,
        skill_level=bot_move.skill_level,
        is_injected_error=bot_move.is_injected_error,
    )
