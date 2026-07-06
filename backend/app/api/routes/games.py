import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import get_current_user
from app.core.database import get_db
from app.models.pg.models import Game, User
from app.models.schemas import GameCreate, GameResponse

router = APIRouter(prefix="/games", tags=["games"])


@router.post("", response_model=GameResponse)
async def create_game(
    body: GameCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Game:
    if body.opponent_id:
        opponent = await db.get(User, body.opponent_id)
        if opponent is None:
            raise HTTPException(status_code=404, detail="Opponent not found")
        game = Game(white_id=user.id, black_id=opponent.id)
    else:
        game = Game(white_id=user.id, black_id=user.id)

    db.add(game)
    await db.commit()
    await db.refresh(game)
    return game


@router.get("/{game_id}", response_model=GameResponse)
async def get_game(
    game_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Game:
    game = await db.get(Game, game_id)
    if game is None:
        raise HTTPException(status_code=404, detail="Game not found")
    if user.id not in (game.white_id, game.black_id):
        raise HTTPException(status_code=403, detail="Not a participant")
    return game


@router.get("", response_model=list[GameResponse])
async def list_games(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    source_platform: str | None = None,
) -> list[Game]:
    query = select(Game).where((Game.white_id == user.id) | (Game.black_id == user.id))
    if source_platform:
        query = query.where(Game.source_platform == source_platform)
    query = query.order_by(Game.played_at.desc())
    result = await db.execute(query)
    return list(result.scalars().all())
