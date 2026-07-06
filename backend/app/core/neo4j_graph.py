import hashlib
from typing import Any

from neo4j import AsyncGraphDatabase, AsyncDriver

from app.config import get_settings

_driver: AsyncDriver | None = None


def fen_hash(fen: str) -> str:
    return hashlib.sha256(fen.encode()).hexdigest()[:16]


async def init_neo4j() -> AsyncDriver:
    global _driver
    settings = get_settings()
    _driver = AsyncGraphDatabase.driver(
        settings.NEO4J_URI,
        auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD),
    )
    return _driver


async def close_neo4j() -> None:
    global _driver
    if _driver is not None:
        await _driver.close()
        _driver = None


def get_neo4j() -> AsyncDriver:
    if _driver is None:
        raise RuntimeError("Neo4j not initialised")
    return _driver


async def ingest_game(pgn: str, player_id: str, game_id: str) -> None:
    import chess
    import chess.pgn
    from io import StringIO

    driver = get_neo4j()
    game = chess.pgn.read_game(StringIO(pgn))
    if game is None:
        return

    board = game.board()
    prev_fen = board.fen()
    prev_hash = fen_hash(prev_fen)

    async with driver.session() as session:
        await session.run(
            "MERGE (p:Position {fen: $fen, hash: $hash})",
            fen=prev_fen,
            hash=prev_hash,
        )

        for move in game.mainline_moves():
            uci = move.uci()
            san = board.san(move)
            board.push(move)
            next_fen = board.fen()
            next_hash = fen_hash(next_fen)

            await session.run(
                """
                MERGE (a:Position {fen: $prev_fen, hash: $prev_hash})
                MERGE (b:Position {fen: $next_fen, hash: $next_hash})
                MERGE (a)-[r:PLAYED_MOVE {uci: $uci, san: $san, player_id: $player_id, game_id: $game_id}]->(b)
                ON CREATE SET r.play_count = 1
                ON MATCH SET r.play_count = r.play_count + 1
                """,
                prev_fen=prev_fen,
                prev_hash=prev_hash,
                next_fen=next_fen,
                next_hash=next_hash,
                uci=uci,
                san=san,
                player_id=player_id,
                game_id=game_id,
            )

            prev_fen = next_fen
            prev_hash = next_hash


async def get_opening_tree(start_fen: str, depth: int = 5, limit: int = 20) -> list[dict[str, Any]]:
    driver = get_neo4j()
    start_hash = fen_hash(start_fen)

    depth = max(1, min(depth, 10))
    query = f"""
            MATCH path = (start:Position {{hash: $start_hash}})-[:PLAYED_MOVE*1..{depth}]->(end:Position)
            WITH path, [r IN relationships(path) | r.play_count] AS counts
            ORDER BY counts[0] DESC
            LIMIT $limit
            RETURN [n IN nodes(path) | {{fen: n.fen, hash: n.hash}}] AS nodes,
                   [r IN relationships(path) | {{uci: r.uci, san: r.san, play_count: r.play_count}}] AS edges,
                   counts
            """
    async with driver.session() as session:
        result = await session.run(
            query,
            start_hash=start_hash,
            limit=limit,
        )
        records = await result.data()
        return records
