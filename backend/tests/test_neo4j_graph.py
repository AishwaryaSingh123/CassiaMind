import hashlib

import pytest

from app.core.neo4j_graph import fen_hash, ingest_game, get_opening_tree


def test_fen_hash_deterministic():
    fen = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
    assert fen_hash(fen) == hashlib.sha256(fen.encode()).hexdigest()[:16]
    assert fen_hash(fen) == fen_hash(fen)


@pytest.mark.asyncio
async def test_ingest_game_calls_neo4j(neo4j_driver):
    from app.core import neo4j_graph

    neo4j_graph._driver = neo4j_driver
    pgn = '[Event "?"]\n\n1. e4 e5 2. Nf3 *\n'
    await ingest_game(pgn, "player-1", "game-1")
    assert neo4j_driver.session.called


@pytest.mark.asyncio
async def test_opening_tree_query(neo4j_driver):
    from app.core import neo4j_graph

    neo4j_graph._driver = neo4j_driver
    start_fen = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
    paths = await get_opening_tree(start_fen, depth=3)
    assert isinstance(paths, list)
