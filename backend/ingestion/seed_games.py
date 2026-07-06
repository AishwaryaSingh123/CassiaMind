"""Synthetic PGN game generator for CaissaMinds development/testing.

Produces a configurable number of procedurally generated chess games using
pseudo-random legal-move walks weighted by piece mobility.  Each game receives
realistic PGN headers (Elo ratings, ECO tag approximation, time control).

Usage::

    python -m ingestion.seed_games               # generates 50 games → seed_games.pgn
    python -m ingestion.seed_games --count 100   # custom count
"""

from __future__ import annotations

import argparse
import logging
import random
import sys
from datetime import datetime, timedelta, timezone
from io import StringIO
from pathlib import Path

import chess
import chess.pgn

logger = logging.getLogger(__name__)

# ECO approximation — first-move families for header authenticity.
_ECO_MAP: dict[str, str] = {
    "e2e4": "B00",
    "d2d4": "A40",
    "c2c4": "A10",
    "g1f3": "A05",
}

_OPENINGS: dict[str, str] = {
    "e2e4": "King's Pawn Opening",
    "d2d4": "Queen's Pawn Opening",
    "c2c4": "English Opening",
    "g1f3": "Réti Opening",
}

_TIME_CONTROLS = ["180+2", "300+0", "600+0", "180+0", "60+0"]
_USERNAMES = [
    "AlphaKnight", "DeepRook", "TacticalBishop", "EndgamePawn",
    "OpeningExpert", "BlunderMaster", "CaissaBot", "MiddleGamePro",
    "TimeScrambler", "PositionalGenius",
]


def _weighted_random_move(board: chess.Board, rng: random.Random) -> chess.Move:
    """Select a legal move with light mobility weighting for realism.

    Captures and checks are given a 3× weight; other moves are equal-weight.
    """
    legal = list(board.legal_moves)
    weights = []
    for move in legal:
        w = 1
        if board.is_capture(move):
            w = 3
        if board.gives_check(move):
            w = 3
        weights.append(w)
    return rng.choices(legal, weights=weights, k=1)[0]


def _determine_result(board: chess.Board, move_count: int, rng: random.Random) -> str:
    """Map end-of-game board state to a PGN result string."""
    if board.is_checkmate():
        return "0-1" if board.turn == chess.WHITE else "1-0"
    if board.is_stalemate() or board.is_insufficient_material():
        return "1/2-1/2"
    # Artificially resigned game (long game → slightly higher resign rate)
    if move_count > 30 and rng.random() < 0.4:
        return rng.choice(["1-0", "0-1"])
    return "1/2-1/2"


def generate_game(
    seed: int,
    max_moves: int = 60,
    base_elo: int = 1400,
    elo_spread: int = 300,
) -> chess.pgn.Game:
    """Generate a single synthetic game.

    Args:
        seed: RNG seed for reproducibility.
        max_moves: Maximum half-moves before forcing game end.
        base_elo: Base Elo rating around which players are scattered.
        elo_spread: ±spread applied to each player's rating.

    Returns:
        A :class:`chess.pgn.Game` with complete headers and mainline moves.
    """
    rng = random.Random(seed)
    board = chess.Board()
    node: chess.pgn.GameNode = chess.pgn.Game()
    move_count = 0

    first_move: str | None = None
    while not board.is_game_over() and move_count < max_moves:
        move = _weighted_random_move(board, rng)
        if move_count == 0:
            first_move = move.uci()
        node = node.add_variation(move)  # type: ignore[assignment]
        board.push(move)
        move_count += 1

    result = _determine_result(board, move_count, rng)

    game = node.game()
    white_elo = base_elo + rng.randint(-elo_spread, elo_spread)
    black_elo = base_elo + rng.randint(-elo_spread, elo_spread)
    played_at = datetime.now(timezone.utc) - timedelta(days=rng.randint(0, 365))

    eco = _ECO_MAP.get(first_move or "", "A00")
    opening = _OPENINGS.get(first_move or "", "Irregular Opening")

    game.headers.update(
        {
            "Event": "CaissaMinds Practice Game",
            "Site": "caissaminds.app",
            "Date": played_at.strftime("%Y.%m.%d"),
            "UTCDate": played_at.strftime("%Y.%m.%d"),
            "UTCTime": played_at.strftime("%H:%M:%S"),
            "White": rng.choice(_USERNAMES),
            "Black": rng.choice(_USERNAMES),
            "Result": result,
            "WhiteElo": str(white_elo),
            "BlackElo": str(black_elo),
            "TimeControl": rng.choice(_TIME_CONTROLS),
            "ECO": eco,
            "Opening": opening,
            "Termination": "Normal",
        }
    )
    game.headers["Result"] = result  # ensure mainline result matches
    return game


def generate_bulk(count: int = 50, base_seed: int = 42) -> list[chess.pgn.Game]:
    """Generate *count* synthetic games with deterministic seeds.

    Args:
        count: Number of games to produce.
        base_seed: Seed offset; game *i* uses seed ``base_seed + i``.
    """
    return [generate_game(seed=base_seed + i) for i in range(count)]


def games_to_pgn_blob(games: list[chess.pgn.Game]) -> str:
    """Serialise a list of games to a single PGN string."""
    buf = StringIO()
    for g in games:
        exporter = chess.pgn.FileExporter(buf)
        g.accept(exporter)
        buf.write("\n")
    return buf.getvalue()


def main(argv: list[str] | None = None) -> None:
    """CLI entry point for synthetic game generation."""
    parser = argparse.ArgumentParser(description="Generate synthetic PGN games.")
    parser.add_argument("--count", type=int, default=50, help="Number of games (default: 50)")
    parser.add_argument("--seed", type=int, default=42, help="Base RNG seed (default: 42)")
    parser.add_argument("--out", default="seed_games.pgn", help="Output file path")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    games = generate_bulk(count=args.count, base_seed=args.seed)
    blob = games_to_pgn_blob(games)
    Path(args.out).write_text(blob, encoding="utf-8")
    logger.info("Wrote %d games to %s (%d bytes).", args.count, args.out, len(blob))


if __name__ == "__main__":
    main(sys.argv[1:])
