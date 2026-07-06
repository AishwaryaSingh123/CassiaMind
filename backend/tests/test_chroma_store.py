import pytest
from unittest.mock import MagicMock, patch


@pytest.fixture
def chroma_client(tmp_path):
    import chromadb

    from app.core import chroma_store

    chroma_store._client = chromadb.PersistentClient(path=str(tmp_path / "chroma"))
    yield chroma_store
    chroma_store._client = None


def test_upsert_and_query_by_player(chroma_client):
    from app.core.chroma_store import query_similar_blunders, upsert_position

    embedding = [0.1] * 768
    upsert_position(
        fen="rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1",
        player_id="player-a",
        uci="e2e4",
        eval_drop=150,
        embedding=embedding,
    )
    upsert_position(
        fen="rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1",
        player_id="player-b",
        uci="e2e4",
        eval_drop=200,
        embedding=embedding,
    )

    results = query_similar_blunders("player-a", "query fen", embedding, top_k=5)
    assert all(r["metadata"]["player_id"] == "player-a" for r in results)
    assert len(results) >= 1
