"""
Game import service for Chess.com and Lichess public APIs.

TECHNICAL: Communicates with external chess platform APIs via HTTP requests to fetch
player archives and parse them into internal Game models.

PLAIN ENGLISH: Downloads your public games from Chess.com or Lichess and saves them to your account.

Phase: 3 | Sprint: R2 | Author: Cursor
"""

from __future__ import annotations

import httpx
from sqlalchemy.orm import Session

from backend.models.game import Game
from backend.services.pgn_service import parse_pgn_moves


async def fetch_chesscom_games(username: str, limit: int = 10) -> list[dict[str, str]]:
    """
    TECHNICAL: Fetches recent monthly PGN archives for username from Chess.com API.
    PLAIN ENGLISH: Downloads recent games for a Chess.com player.
    """
    url = f"https://api.chess.com/pub/player/{username.lower()}/games/archives"
    async with httpx.AsyncClient(timeout=10.0) as client:
        res = await client.get(url)
        if res.status_code != 200:
            return []

        archives = res.json().get("archives", [])
        if not archives:
            return []

        latest_archive_url = archives[-1]
        archive_res = await client.get(latest_archive_url)
        if archive_res.status_code != 200:
            return []

        games_data = archive_res.json().get("games", [])
        results = []
        for g in games_data[-limit:]:
            if "pgn" in g:
                results.append({
                    "external_id": str(g.get("url", "")),
                    "pgn": g["pgn"],
                    "white": g.get("white", {}).get("username", "White"),
                    "black": g.get("black", {}).get("username", "Black"),
                    "result": g.get("white", {}).get("result", "")
                })
        return results


async def fetch_lichess_games(username: str, limit: int = 10) -> list[dict[str, str]]:
    """
    TECHNICAL: Streams recent PGN games for username from Lichess public export API.
    PLAIN ENGLISH: Downloads recent games for a Lichess player.
    """
    url = f"https://lichess.org/api/games/user/{username}?max={limit}&pgnInBody=true"
    headers = {"Accept": "application/x-ndjson"}

    async with httpx.AsyncClient(timeout=15.0) as client:
        res = await client.get(url, headers=headers)
        if res.status_code != 200:
            return []

        # Split PGN stream by double newlines
        raw_pgns = res.text.split("\n\n\n")
        results = []
        for pgn in raw_pgns[:limit]:
            if pgn.strip():
                headers_dict, _, _ = parse_pgn_moves(pgn)
                results.append({
                    "external_id": headers_dict.get("Site", ""),
                    "pgn": pgn,
                    "white": headers_dict.get("White", "White"),
                    "black": headers_dict.get("Black", "Black"),
                    "result": headers_dict.get("Result", "*")
                })
        return results


def save_imported_games(db: Session, user_id: int, platform: str, games_data: list[dict[str, str]]) -> list[Game]:
    """
    TECHNICAL: Deduplicates and persists imported games to PostgreSQL database.
    PLAIN ENGLISH: Saves newly fetched games to your database without duplicating existing ones.
    """
    saved_games: list[Game] = []

    for item in games_data:
        ext_id = item.get("external_id")
        if ext_id:
            existing = db.query(Game).filter(Game.platform == platform, Game.external_id == ext_id).first()
            if existing:
                continue

        new_game = Game(
            user_id=user_id,
            platform=platform,
            external_id=ext_id,
            pgn=item["pgn"],
            white_player=item.get("white"),
            black_player=item.get("black"),
            result=item.get("result")
        )
        db.add(new_game)
        saved_games.append(new_game)

    db.commit()
    return saved_games
