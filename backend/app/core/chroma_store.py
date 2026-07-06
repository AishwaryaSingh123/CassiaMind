from datetime import datetime, timezone
from typing import Any

import chromadb
from chromadb import ClientAPI

from app.config import get_settings
from app.core.neo4j_graph import fen_hash

_client: ClientAPI | None = None
_collection_name = "chess_positions"


def init_chroma() -> ClientAPI:
    global _client
    settings = get_settings()
    _client = chromadb.PersistentClient(path=settings.CHROMA_PERSIST_DIR)
    return _client


def get_chroma() -> ClientAPI:
    if _client is None:
        raise RuntimeError("ChromaDB not initialised")
    return _client


def get_collection():
    client = get_chroma()
    return client.get_or_create_collection(
        name=_collection_name,
        metadata={"hnsw:space": "cosine"},
    )


def upsert_position(
    fen: str,
    player_id: str,
    uci: str,
    eval_drop: int,
    embedding: list[float],
) -> None:
    collection = get_collection()
    doc_id = f"{player_id}_{fen_hash(fen)}"
    timestamp = datetime.now(timezone.utc).isoformat()
    collection.upsert(
        ids=[doc_id],
        documents=[f"FEN: {fen} | Move: {uci} | Eval drop: {eval_drop}cp"],
        metadatas=[
            {
                "player_id": player_id,
                "fen": fen,
                "uci": uci,
                "eval_drop": eval_drop,
                "timestamp": timestamp,
            }
        ],
        embeddings=[embedding],
    )


def query_similar_blunders(
    player_id: str,
    fen: str,
    query_embedding: list[float],
    top_k: int = 5,
) -> list[dict[str, Any]]:
    collection = get_collection()
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        where={"player_id": player_id},
    )
    items: list[dict[str, Any]] = []
    if results["ids"] and results["ids"][0]:
        for i, doc_id in enumerate(results["ids"][0]):
            items.append(
                {
                    "id": doc_id,
                    "document": results["documents"][0][i] if results["documents"] else "",
                    "metadata": results["metadatas"][0][i] if results["metadatas"] else {},
                    "distance": results["distances"][0][i] if results["distances"] else None,
                }
            )
    return items
