import asyncio
from collections.abc import AsyncIterator
from datetime import datetime

import httpx

from app.services.pgn_normaliser import pgn_end_time

CHESSDOTCOM_BASE = "https://api.chess.com/pub"


async def verify_username(username: str) -> bool:
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.get(f"{CHESSDOTCOM_BASE}/player/{username}")
        return r.status_code == 200


async def fetch_monthly_archives(username: str) -> list[str]:
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.get(f"{CHESSDOTCOM_BASE}/player/{username}/games/archives")
        r.raise_for_status()
        return r.json().get("archives", [])


async def fetch_games_from_archive(archive_url: str) -> list[str]:
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.get(archive_url)
        r.raise_for_status()
        games = r.json().get("games", [])
        return [g["pgn"] for g in games if "pgn" in g]


async def fetch_games_since(
    username: str,
    since_dt: datetime | None = None,
    max_games: int = 200,
) -> AsyncIterator[str]:
    archives = await fetch_monthly_archives(username)
    count = 0
    for archive_url in reversed(archives):
        pgns = await fetch_games_from_archive(archive_url)
        await asyncio.sleep(1.1)
        for pgn in pgns:
            if count >= max_games:
                return
            if since_dt and pgn_end_time(pgn) < since_dt:
                return
            yield pgn
            count += 1
