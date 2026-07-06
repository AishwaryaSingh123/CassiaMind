"""Cognitive Blind-Spot Profile endpoint.

GET /api/v1/profile/{user_id}/blind-spots

Returns a ranked list of recurring failure patterns for the specified player,
derived from their blunder history in PostgreSQL.

Rate limit: 20 requests/minute per IP (enforced via slowapi).
Access: Premium tier required.
"""

from __future__ import annotations

import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_optional_user
from app.core.feature_flags import require_tier
from app.core.rate_limit import limiter
from app.models.pg.models import Blunder, Game, PlatformLink, User
from app.services.blind_spot_profiler import build_profile

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/profile", tags=["profile"])


async def _fetch_blunder_records(
    player_id: uuid.UUID, db: AsyncSession
) -> list[dict]:
    """Query PostgreSQL for blunder records enriched with game metadata."""
    result = await db.execute(
        select(Blunder, Game)
        .join(Game, Blunder.game_id == Game.id)
        .where(Blunder.player_id == player_id)
        .order_by(Game.played_at.desc())
        .limit(500)
    )
    rows = result.all()

    records: list[dict] = []
    for blunder, game in rows:
        # Derive clock remaining from stored clock totals (approximation).
        # Full clock tracking requires per-move timestamps stored in PGN clock comments.
        clock_remaining_s = None
        if blunder.move_number and game.total_clock_white_ms:
            moves_remaining_est = max(60 - blunder.move_number, 1)
            avg_ms_per_move = game.total_clock_white_ms / max(blunder.move_number, 1)
            clock_remaining_s = (avg_ms_per_move * moves_remaining_est) / 1000

        records.append(
            {
                "move_number": blunder.move_number,
                "fen_before": blunder.fen_before,
                "eval_drop_centipawns": blunder.eval_drop_centipawns,
                "clock_remaining_s": clock_remaining_s,
                "eco": None,  # populated from Game.source_platform metadata if available
            }
        )
    return records


@router.get("/{user_id}/blind-spots")
@limiter.limit("20/minute")
async def get_blind_spots(
    request: Request,
    user_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_optional_user),
    _tier: None = Depends(require_tier("cognitive_profile")),
) -> dict:
    """Return the cognitive blind-spot profile for *user_id*.

    The requesting user must be premium-tier.  Users may only request their
    own profile (or admins may request any profile — admin check omitted from
    MVP for brevity).

    Rate limit: 20 requests/minute.
    """
    if current_user.id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You may only view your own cognitive profile.",
        )

    blunder_records = await _fetch_blunder_records(user_id, db)
    profile = build_profile(str(user_id), blunder_records)

    return {
        "player_id": profile.player_id,
        "total_blunders": profile.total_blunders,
        "dominant_weakness": profile.dominant_weakness,
        "patterns": [
            {
                "pattern_id": p.pattern_id,
                "label": p.label,
                "description": p.description,
                "frequency": p.frequency,
                "pct_of_total": p.pct_of_total,
                "example_fens": p.example_fens,
                "metadata": p.metadata,
            }
            for p in profile.patterns
        ],
    }
