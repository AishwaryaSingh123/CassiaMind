"""Opening tree builder for CaissaMinds.

Builds an in-memory, queryable opening graph from a list of :class:`ParsedGame`
objects.  Each node is a FEN position; each edge is a played move annotated
with play-count and ECO metadata.  Transpositions are handled automatically
because nodes are keyed by canonical FEN hash.
"""

from __future__ import annotations

import hashlib
import logging
from dataclasses import dataclass, field
from typing import Any

import chess
import chess.pgn

from ingestion.pgn_parser import ParsedGame

logger = logging.getLogger(__name__)

# Maximum ply depth to index (captures the first ~10 opening moves for each colour).
MAX_PLY_DEPTH: int = 20


def _fen_key(fen: str) -> str:
    """Return a 16-char SHA-256 prefix for a FEN string (transposition key)."""
    return hashlib.sha256(fen.encode()).hexdigest()[:16]


@dataclass
class PositionNode:
    """A single board position in the opening tree."""

    fen: str
    fen_key: str
    move_in: str | None = None  # UCI of the move that led here (None for root)


@dataclass
class MoveEdge:
    """A directed edge representing a move between two positions."""

    from_key: str
    to_key: str
    uci: str
    san: str
    play_count: int = 1
    eco_tags: list[str] = field(default_factory=list)
    opening_names: list[str] = field(default_factory=list)


class OpeningTree:
    """In-memory opening graph with transposition support.

    Structure
    ---------
    nodes : dict[fen_key, PositionNode]
    edges : dict[(from_key, uci), MoveEdge]
    """

    def __init__(self) -> None:
        self.nodes: dict[str, PositionNode] = {}
        self.edges: dict[tuple[str, str], MoveEdge] = {}
        self._root_fen = chess.Board().fen()
        root_key = _fen_key(self._root_fen)
        self.nodes[root_key] = PositionNode(fen=self._root_fen, fen_key=root_key)

    # ------------------------------------------------------------------
    # Ingestion
    # ------------------------------------------------------------------

    def ingest_game(self, game: ParsedGame) -> None:
        """Walk a parsed game's moves up to MAX_PLY_DEPTH and update the tree.

        Transpositions are handled implicitly: if two games reach the same FEN
        via different move orders, their edge play-counts accumulate on the
        shared node.
        """
        board = chess.Board()
        prev_key = _fen_key(board.fen())

        for ply, uci in enumerate(game.moves_uci[:MAX_PLY_DEPTH]):
            move = chess.Move.from_uci(uci)
            if move not in board.legal_moves:
                logger.warning("Illegal move %s at ply %d; stopping game.", uci, ply)
                break

            san = board.san(move)
            board.push(move)
            next_fen = board.fen()
            next_key = _fen_key(next_fen)

            if next_key not in self.nodes:
                self.nodes[next_key] = PositionNode(
                    fen=next_fen, fen_key=next_key, move_in=uci
                )

            edge_id = (prev_key, uci)
            if edge_id in self.edges:
                self.edges[edge_id].play_count += 1
                if game.eco and game.eco not in self.edges[edge_id].eco_tags:
                    self.edges[edge_id].eco_tags.append(game.eco)
            else:
                self.edges[edge_id] = MoveEdge(
                    from_key=prev_key,
                    to_key=next_key,
                    uci=uci,
                    san=san,
                    play_count=1,
                    eco_tags=[game.eco] if game.eco else [],
                    opening_names=[game.opening] if game.opening else [],
                )

            prev_key = next_key

    def ingest_all(self, games: list[ParsedGame]) -> None:
        """Ingest a batch of parsed games; invalid games are skipped."""
        ingested = 0
        for game in games:
            if not game.is_valid or not game.moves_uci:
                continue
            self.ingest_game(game)
            ingested += 1
        logger.info("OpeningTree: ingested %d/%d games.", ingested, len(games))

    # ------------------------------------------------------------------
    # Querying
    # ------------------------------------------------------------------

    def get_moves_from(self, fen: str, top_n: int = 10) -> list[dict[str, Any]]:
        """Return the top-N most-played continuations from a given FEN.

        Each entry contains: ``uci``, ``san``, ``play_count``, ``eco``, ``to_fen``.
        Returns an empty list when the position is not in the tree.
        """
        key = _fen_key(fen)
        candidates = [
            edge for (from_key, _), edge in self.edges.items() if from_key == key
        ]
        candidates.sort(key=lambda e: e.play_count, reverse=True)
        return [
            {
                "uci": e.uci,
                "san": e.san,
                "play_count": e.play_count,
                "eco": e.eco_tags[0] if e.eco_tags else None,
                "to_fen": self.nodes[e.to_key].fen if e.to_key in self.nodes else None,
            }
            for e in candidates[:top_n]
        ]

    def node_count(self) -> int:
        """Return the total number of unique positions in the tree."""
        return len(self.nodes)

    def edge_count(self) -> int:
        """Return the total number of unique (position, move) pairs."""
        return len(self.edges)

    def stats(self) -> dict[str, int]:
        """Return summary statistics for the tree."""
        return {"nodes": self.node_count(), "edges": self.edge_count()}


def build_tree(games: list[ParsedGame]) -> OpeningTree:
    """Convenience factory: create and populate an :class:`OpeningTree` from a game list."""
    tree = OpeningTree()
    tree.ingest_all(games)
    return tree
