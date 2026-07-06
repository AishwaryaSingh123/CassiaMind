import asyncio
import json
import uuid

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import get_current_user
from app.core.deps import get_optional_user
from app.core.database import get_db
from app.core.neo4j_graph import get_opening_tree
from app.core.redis_cache import get_redis
from app.models.pg.models import Blunder, Game, User
from app.models.schemas import AnalysisStatusResponse, BlunderResponse, OpeningTreePath

router = APIRouter(tags=["analysis"])


@router.get("/analysis/{game_id}/status", response_model=AnalysisStatusResponse)
async def analysis_status(
    game_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AnalysisStatusResponse:
    game = await db.get(Game, game_id)
    if game is None:
        raise HTTPException(status_code=404, detail="Game not found")
    if user.id not in (game.white_id, game.black_id):
        raise HTTPException(status_code=403, detail="Not a participant")

    count_result = await db.execute(
        select(func.count()).select_from(Blunder).where(Blunder.game_id == game_id)
    )
    count = count_result.scalar() or 0
    status = "complete" if count > 0 else "pending"
    return AnalysisStatusResponse(game_id=game_id, status=status, blunder_count=count)


@router.get("/analysis/{game_id}/blunders", response_model=list[BlunderResponse])
async def list_blunders(
    game_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[Blunder]:
    game = await db.get(Game, game_id)
    if game is None:
        raise HTTPException(status_code=404, detail="Game not found")
    if user.id not in (game.white_id, game.black_id):
        raise HTTPException(status_code=403, detail="Not a participant")

    result = await db.execute(select(Blunder).where(Blunder.game_id == game_id))
    return list(result.scalars().all())


@router.get("/analysis/{game_id}/stream")
async def analysis_stream(
    game_id: uuid.UUID,
    user: User = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    game = await db.get(Game, game_id)
    if game is None:
        raise HTTPException(status_code=404, detail="Game not found")
    if user.id not in (game.white_id, game.black_id):
        raise HTTPException(status_code=403, detail="Not a participant")

    async def event_generator():
        redis = get_redis()
        pubsub = redis.pubsub()
        await pubsub.subscribe(f"analysis:{game_id}")

        result = await db.execute(select(Blunder).where(Blunder.game_id == game_id))
        existing = list(result.scalars().all())
        if existing:
            payload = {
                "status": "complete",
                "blunders": [
                    {
                        "move_number": b.move_number,
                        "uci": b.uci,
                        "fen_before": b.fen_before,
                        "eval_drop_centipawns": b.eval_drop_centipawns,
                        "coaching_text": b.coaching_text,
                    }
                    for b in existing
                ],
            }
            yield f"data: {json.dumps(payload)}\n\n"
            await pubsub.unsubscribe(f"analysis:{game_id}")
            return

        timeout = 60
        elapsed = 0
        while elapsed < timeout:
            message = await pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
            if message and message["type"] == "message":
                data = message["data"]
                if isinstance(data, bytes):
                    data = data.decode()
                for blunder in json.loads(data).get("blunders", []):
                    text = blunder.get("coaching_text", "")
                    for i in range(0, len(text), 20):
                        chunk = {"token": text[i : i + 20], "blunder_id": blunder.get("id")}
                        yield f"data: {json.dumps(chunk)}\n\n"
                        await asyncio.sleep(0.05)
                yield f"data: {json.dumps({'status': 'complete'})}\n\n"
                break
            elapsed += 1
            yield f"data: {json.dumps({'status': 'pending'})}\n\n"

        await pubsub.unsubscribe(f"analysis:{game_id}")

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.get("/openings/tree", response_model=list[OpeningTreePath])
async def opening_tree(
    fen: str,
    depth: int = 5,
    user: User = Depends(get_current_user),
) -> list[dict]:
    paths = await get_opening_tree(fen, depth=depth)
    return paths
