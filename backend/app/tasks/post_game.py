import asyncio
import uuid
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import get_settings
from app.core.chroma_store import init_chroma
from app.core.neo4j_graph import init_neo4j, ingest_game
from app.core.redis_cache import init_redis, publish_analysis
from app.models.pg.models import Blunder, Game, User, GameAnalysis, CoachingProfile
from app.services.engine_eval import detect_blunders
from app.services.gemini_rag import generate_coaching_text, store_blunder_embedding
from app.tasks.celery_app import celery_app


def _run_async(coro):
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


async def _process_game(game_id: str) -> dict:
    settings = get_settings()
    init_chroma()
    await init_redis()
    await init_neo4j()

    engine = create_async_engine(settings.DATABASE_URL)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async with session_factory() as db:
        result = await db.execute(select(Game).where(Game.id == UUID(game_id)))
        game = result.scalar_one_or_none()
        if game is None:
            return {"status": "error", "message": "Game not found"}

        blunder_moves = detect_blunders(game.pgn)
        blunder_records: list[Blunder] = []

        for b in blunder_moves:
            move_idx = b["move_number"]
            player_id = game.white_id if move_idx % 2 == 1 else game.black_id

            store_blunder_embedding(
                b["fen_before"],
                str(player_id),
                b["uci"],
                b["eval_drop"],
            )

            coaching = generate_coaching_text(
                b["fen_before"],
                b["uci"],
                b.get("san", b["uci"]),
                b["eval_drop"],
                str(player_id),
            )

            blunder = Blunder(
                game_id=game.id,
                player_id=player_id,
                move_number=b["move_number"],
                uci=b["uci"],
                fen_before=b["fen_before"],
                eval_drop_centipawns=b["eval_drop"],
                coaching_text=coaching,
            )
            db.add(blunder)
            blunder_records.append(blunder)

        await db.commit()

        for b in blunder_records:
            await db.refresh(b)

        white_result = await db.execute(select(User).where(User.id == game.white_id))
        white = white_result.scalar_one()
        await ingest_game(game.pgn, str(white.id), str(game.id))

        # Create GameAnalysis
        blunders_w = len([b for b in blunder_records if b.player_id == game.white_id])
        blunders_b = len([b for b in blunder_records if b.player_id == game.black_id])
        analysis = GameAnalysis(
            game_id=game.id,
            accuracy_white=95.0 - (blunders_w * 5),
            accuracy_black=95.0 - (blunders_b * 5),
            blunders_white=blunders_w,
            blunders_black=blunders_b,
        )
        db.add(analysis)

        # Update CoachingProfiles
        for pid in [game.white_id, game.black_id]:
            profile = await db.scalar(select(CoachingProfile).where(CoachingProfile.user_id == pid))
            if not profile:
                profile = CoachingProfile(user_id=pid)
                db.add(profile)
            
            p_blunders = blunders_w if pid == game.white_id else blunders_b
            if p_blunders > 2:
                profile.weaknesses = list(set(profile.weaknesses + ["Tactical vision"]))
                profile.recommended_focus = "Focus on tactical puzzles to reduce blunders."
            else:
                profile.strengths = list(set(profile.strengths + ["Solid play"]))
                profile.archetype = "Solid Positional"
        
        await db.commit()

        payload = {
            "status": "complete",
            "game_id": game_id,
            "blunders": [
                {
                    "id": str(b.id),
                    "move_number": b.move_number,
                    "uci": b.uci,
                    "fen_before": b.fen_before,
                    "eval_drop_centipawns": b.eval_drop_centipawns,
                    "coaching_text": b.coaching_text,
                    "player_id": str(b.player_id),
                }
                for b in blunder_records
            ],
        }

        await publish_analysis(game_id, payload)
        await engine.dispose()
        return payload


@celery_app.task(bind=True, max_retries=3)
def post_game_analysis(self, game_id: str) -> dict:
    try:
        return _run_async(_process_game(game_id))
    except Exception as exc:
        raise self.retry(exc=exc, countdown=2 ** self.request.retries)
