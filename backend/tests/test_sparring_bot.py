"""Tests for the Sparring Bot — every returned move must pass board.is_legal()."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import chess
import pytest

from app.engine.sparring_bot import (
    BotMove,
    SparringBot,
    _elo_to_skill,
    _inject_blunder,
    _sample_from_top_k,
)


# ──────────────────────────────────────────────────────────────────────────────
# Unit helpers
# ──────────────────────────────────────────────────────────────────────────────

def test_elo_to_skill_mapping():
    assert _elo_to_skill(800) == 0
    assert _elo_to_skill(1200) == 5
    assert _elo_to_skill(2200) == 20
    assert _elo_to_skill(500) == 0  # below table → lowest skill


def test_inject_blunder_returns_legal_move():
    import random
    board = chess.Board()
    rng = random.Random(42)
    move = _inject_blunder(board, rng)
    assert move is not None
    assert board.is_legal(move), f"inject_blunder returned illegal move: {move}"


def test_inject_blunder_on_complex_position():
    import random
    fen = "r1bq1rk1/pppp1ppp/2n2n2/2b1p3/2B1P3/2NP1N2/PPP2PPP/R1BQK2R w KQ - 4 6"
    board = chess.Board(fen)
    rng = random.Random(7)
    move = _inject_blunder(board, rng)
    assert move is not None
    assert board.is_legal(move)


# ──────────────────────────────────────────────────────────────────────────────
# SparringBot — mocked Stockfish
# ──────────────────────────────────────────────────────────────────────────────

def _make_bot(skill: int = 5, seed: int = 0) -> tuple[SparringBot, MagicMock]:
    """Create a SparringBot with a mocked Stockfish engine."""
    with patch("app.engine.sparring_bot.Stockfish") as MockStockfish:
        mock_engine = MagicMock()
        MockStockfish.return_value = mock_engine
        bot = SparringBot(target_elo=1200, top_k=3, blunder_rate=0.0, seed=seed)
    return bot, mock_engine


def test_get_move_returns_legal_move_starting_position():
    """Bot must return a legal move from the starting position."""
    bot, engine = _make_bot(seed=1)
    engine.get_top_moves.return_value = [
        {"Move": "e2e4", "Centipawn": 30},
        {"Move": "d2d4", "Centipawn": 20},
    ]
    result = bot.get_move(chess.STARTING_FEN)
    board = chess.Board(chess.STARTING_FEN)
    returned_move = chess.Move.from_uci(result.uci)
    assert board.is_legal(returned_move), f"Returned move {result.uci} is illegal"


def test_get_move_returns_legal_move_after_e4():
    """Bot must return a legal reply in the King's Pawn opening."""
    fen = "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1"
    bot, engine = _make_bot(seed=2)
    engine.get_top_moves.return_value = [
        {"Move": "e7e5", "Centipawn": 0},
        {"Move": "c7c5", "Centipawn": -5},
    ]
    result = bot.get_move(fen)
    board = chess.Board(fen)
    returned_move = chess.Move.from_uci(result.uci)
    assert board.is_legal(returned_move), f"Returned move {result.uci} is illegal"


def test_get_move_falls_back_to_best_move():
    """When top_k returns empty, bot should fall back to Stockfish best move."""
    bot, engine = _make_bot(seed=3)
    engine.get_top_moves.return_value = []
    engine.get_best_move.return_value = "e2e4"
    result = bot.get_move(chess.STARTING_FEN)
    board = chess.Board(chess.STARTING_FEN)
    assert board.is_legal(chess.Move.from_uci(result.uci))


def test_get_move_raises_on_game_over():
    """Bot must raise ValueError when called on a finished position."""
    bot, engine = _make_bot()
    # Fool's mate — checkmate.
    board = chess.Board()
    for uci in ["f2f3", "e7e5", "g2g4", "d8h4"]:
        board.push(chess.Move.from_uci(uci))
    assert board.is_game_over()
    with pytest.raises(ValueError, match="No legal moves"):
        bot.get_move(board.fen())


def test_bot_move_response_structure():
    """BotMove fields must be of the correct types."""
    bot, engine = _make_bot(seed=4)
    engine.get_top_moves.return_value = [{"Move": "e2e4", "Centipawn": 30}]
    result = bot.get_move(chess.STARTING_FEN)
    assert isinstance(result, BotMove)
    assert isinstance(result.uci, str) and len(result.uci) in (4, 5)
    assert isinstance(result.san, str)
    assert isinstance(result.think_time_ms, int) and result.think_time_ms > 0
    assert isinstance(result.skill_level, int)


@pytest.mark.parametrize("fen", [
    chess.STARTING_FEN,
    "r1bqkbnr/pppp1ppp/2n5/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 2 3",
    "8/8/8/8/8/k7/8/K7 w - - 0 1",  # King endgame
])
def test_all_sampled_moves_are_legal(fen):
    """Parametrised: bot must return only legal moves across diverse positions."""
    board = chess.Board(fen)
    if board.is_game_over():
        pytest.skip("Position is already game over")
    bot, engine = _make_bot(seed=99)
    legal_ucis = [m.uci() for m in board.legal_moves]
    engine.get_top_moves.return_value = [
        {"Move": legal_ucis[0], "Centipawn": 20}
    ] if legal_ucis else []
    engine.get_best_move.return_value = legal_ucis[0] if legal_ucis else None
    result = bot.get_move(fen)
    returned_move = chess.Move.from_uci(result.uci)
    assert board.is_legal(returned_move), f"Illegal move {result.uci} for FEN: {fen}"
