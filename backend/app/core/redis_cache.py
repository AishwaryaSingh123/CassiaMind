import json
from typing import Any

import redis.asyncio as aioredis

from app.config import get_settings

GAME_TTL = 86_400

_pool: aioredis.Redis | None = None


async def init_redis() -> aioredis.Redis:
    global _pool
    settings = get_settings()
    _pool = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
    return _pool


async def close_redis() -> None:
    global _pool
    if _pool is not None:
        await _pool.aclose()
        _pool = None


def get_redis() -> aioredis.Redis:
    if _pool is None:
        raise RuntimeError("Redis not initialised")
    return _pool


async def set_game_state(room_id: str, state: dict[str, Any]) -> None:
    redis = get_redis()
    await redis.set(f"game:{room_id}:state", json.dumps(state), ex=GAME_TTL)


async def get_game_state(room_id: str) -> dict[str, Any] | None:
    redis = get_redis()
    raw = await redis.get(f"game:{room_id}:state")
    if raw is not None:
        return json.loads(raw)
    return None


async def set_session(token: str, user_id: str) -> None:
    redis = get_redis()
    await redis.set(f"session:{token}", user_id, ex=GAME_TTL)


async def get_session(token: str) -> str | None:
    redis = get_redis()
    return await redis.get(f"session:{token}")


async def publish_analysis(game_id: str, payload: dict[str, Any]) -> None:
    redis = get_redis()
    await redis.publish(f"analysis:{game_id}", json.dumps(payload))


async def set_oauth_pkce(state: str, code_verifier: str, user_id: str) -> None:
    redis = get_redis()
    await redis.set(
        f"oauth:pkce:{state}",
        json.dumps({"code_verifier": code_verifier, "user_id": user_id}),
        ex=600,
    )


async def get_oauth_pkce(state: str) -> dict[str, str] | None:
    redis = get_redis()
    raw = await redis.get(f"oauth:pkce:{state}")
    if raw is None:
        return None
    await redis.delete(f"oauth:pkce:{state}")
    return json.loads(raw)


async def publish_import(job_id: str, payload: dict[str, Any]) -> None:
    redis = get_redis()
    await redis.publish(f"import:{job_id}", json.dumps(payload))
