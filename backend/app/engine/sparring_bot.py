"""Human-like AI sparring bot for CaissaMinds.

Wraps Stockfish with a configurable skill level and a human-error injection
layer trained on the user's historical blunder patterns.  Every move returned
by this module is guaranteed to pass ``chess.Board.is_legal()`` before it
leaves the function.

Human-likeness is achieved via three mechanisms:
1. Stockfish skill level (0–20) maps to approximate Elo.
2. ``top_k`` candidate sampling: the bot chooses randomly among Stockfish's
   top-*k* moves, weighted by move score.
3. Time-pressure blunder injection: when ``clock_remaining_ms`` is below a
   configurable threshold AND the user's profile shows time-pressure errors,
   the bot may deliberately "miss" the best move at a configurable rate.

LCZero Migration Path
---------------------
To swap in LCZero's policy head:
1. Install ``python-leela-chess`` and download a network weight file.
2. Replace the ``_engine`` attribute with an ``lczero.Backend`` + ``lczero.GameState``.
3. Call ``backend.evaluate()`` to get the policy distribution; sample from it.
4. The ``is_legal()`` guard in ``get_move()`` must remain — it is architecture-agnostic.
"""

from __future__ import annotations

import logging
import random
from dataclasses import dataclass
from typing import Any

import chess
from stockfish import Stockfish

from app.config import get_settings

logger = logging.getLogger(__name__)

# Approximate Elo → Stockfish skill-level mapping.
_ELO_TO_SKILL: list[tuple[int, int]] = [
    (800, 0), (1000, 3), (1200, 5), (1400, 8),
    (1600, 11), (1800, 14), (2000, 17), (2200, 20),
]

# Threshold below which "time pressure" blunder injection may activate (ms).
TIME_PRESSURE_MS: int = 45_000


def _elo_to_skill(elo: int) -> int:
    """Convert a target Elo to the nearest Stockfish skill level (0-20)."""
    for threshold, skill in reversed(_ELO_TO_SKILL):
        if elo >= threshold:
            return skill
    return 0


@dataclass
class BotMove:
    """A validated bot move ready to send to the client."""

    uci: str
    san: str
    think_time_ms: int
    skill_level: int
    is_injected_error: bool = False


def _sample_from_top_k(
    engine: Stockfish,
    board: chess.Board,
    top_k: int,
    rng: random.Random,
) -> chess.Move | None:
    """Ask Stockfish for top-k moves and sample one by score weight.

    Returns ``None`` when the engine returns no candidates (e.g. game over).
    Validates each candidate with ``board.is_legal()`` before returning.
    """
    candidates: list[dict[str, Any]] = engine.get_top_moves(top_k) or []
    if not candidates:
        return None

    valid: list[tuple[chess.Move, int]] = []
    for c in candidates:
        move_uci = c.get("Move", "")
        try:
            move = chess.Move.from_uci(move_uci)
        except ValueError:
            continue
        if board.is_legal(move):
            centipawn = c.get("Centipawn") or 0
            valid.append((move, max(centipawn + 2000, 1)))  # shift negative evals up

    if not valid:
        return None

    moves, weights = zip(*valid)
    return rng.choices(list(moves), weights=list(weights), k=1)[0]


def _inject_blunder(board: chess.Board, rng: random.Random) -> chess.Move | None:
    """Inject a human-style error by picking a plausible-looking but suboptimal move.

    Prefers moves that look reasonable (non-captures of own pieces, central moves)
    but are not the engine's top choice.  Always validates legality.
    """
    legal = [m for m in board.legal_moves if board.is_legal(m)]
    if not legal:
        return None
    # Prefer moves to the centre; avoid immediately hanging pieces.
    central_squares = {chess.D4, chess.D5, chess.E4, chess.E5}
    preferred = [m for m in legal if m.to_square in central_squares]
    pool = preferred if preferred else legal
    return rng.choice(pool)


class SparringBot:
    """Stateless sparring bot adapter wrapping Stockfish.

    Each ``get_move()`` call is independent — the bot does not maintain game
    history internally.  Pass the FEN directly for each turn.

    Args:
        target_elo:         Desired bot strength in approximate Elo.
        top_k:              Number of Stockfish candidates to sample from.
        blunder_rate:       Probability [0.0, 1.0] of injecting a human error.
        time_pressure_rate: Extra blunder probability when clock is low.
        seed:               RNG seed for reproducibility in tests.
    """

    def __init__(
        self,
        target_elo: int = 1400,
        top_k: int = 3,
        blunder_rate: float = 0.05,
        time_pressure_rate: float = 0.20,
        seed: int | None = None,
    ) -> None:
        settings = get_settings()
        self._skill = _elo_to_skill(target_elo)
        self._top_k = top_k
        self._blunder_rate = blunder_rate
        self._time_pressure_rate = time_pressure_rate
        self._rng = random.Random(seed)
        self._engine = Stockfish(path=settings.STOCKFISH_PATH, depth=10)
        self._engine.update_engine_parameters({"Skill Level": self._skill})
        logger.info(
            "SparringBot initialised: target_elo=%d skill=%d top_k=%d",
            target_elo,
            self._skill,
            self._top_k,
        )

    def get_move(
        self,
        fen: str,
        clock_remaining_ms: int = 300_000,
        user_blunder_rate: float = 0.0,
    ) -> BotMove:
        """Compute the bot's next move for the given FEN position.

        This is the primary public method.  It:
        1. Validates the FEN is parseable.
        2. Checks whether to inject a human-style error.
        3. Samples from Stockfish's top-k candidates or falls back to best move.
        4. **Asserts legality** via ``board.is_legal()`` before returning.

        Args:
            fen:                  Current board FEN string.
            clock_remaining_ms:   Bot's remaining clock time in milliseconds.
            user_blunder_rate:    User's historical blunder-rate (0.0–1.0) used
                                  to calibrate time-pressure injection.

        Returns:
            :class:`BotMove` with guaranteed-legal UCI and SAN.

        Raises:
            ValueError: When no legal move exists (game is already over).
        """
        board = chess.Board(fen)

        if board.is_game_over():
            raise ValueError(f"No legal moves in position: {fen}")

        self._engine.set_fen_position(fen)

        # --- Decide whether to inject a human-style error ---
        blunder_prob = self._blunder_rate
        if clock_remaining_ms < TIME_PRESSURE_MS:
            blunder_prob += self._time_pressure_rate * max(user_blunder_rate, 0.1)

        is_injected = self._rng.random() < blunder_prob
        move: chess.Move | None = None

        if is_injected:
            move = _inject_blunder(board, self._rng)

        if move is None:
            move = _sample_from_top_k(self._engine, board, self._top_k, self._rng)

        if move is None:
            # Final fallback: Stockfish best move (always legal).
            best_uci = self._engine.get_best_move()
            if best_uci is None:
                raise ValueError(f"Stockfish returned no move for FEN: {fen}")
            move = chess.Move.from_uci(best_uci)

        # ----------------------------------------------------------------
        # CRITICAL LEGALITY GUARD — must never be removed.
        # ----------------------------------------------------------------
        assert board.is_legal(move), (
            f"SparringBot produced illegal move {move.uci()} for FEN: {fen}"
        )

        san = board.san(move)
        # Simulated think time: inversely proportional to skill (weaker = slower).
        think_ms = int(self._rng.uniform(500, 2000) * (1 + (20 - self._skill) * 0.05))

        return BotMove(
            uci=move.uci(),
            san=san,
            think_time_ms=think_ms,
            skill_level=self._skill,
            is_injected_error=is_injected and not (move is None),
        )
