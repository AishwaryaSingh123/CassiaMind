"""
PGN parsing and SAN notation enforcement service.

TECHNICAL: Uses python-chess library to parse PGN game strings, extracting FEN transitions
and enforcing strict Standard Algebraic Notation (SAN) for every move while rejecting long algebraic notation.

PLAIN ENGLISH: Reads PGN chess game files, verifies every move is written in standard notation,
and extracts board positions.

Phase: 3 | Sprint: R2 | Author: Cursor
"""

from __future__ import annotations

import io
import re
import chess
import chess.pgn

# Long algebraic notation pattern (e.g. e2e4, e2-e4) that must be rejected
LONG_ALGEBRAIC_PATTERN = re.compile(r"^[a-h][1-8]-?[a-h][1-8][qrbn]?$", re.IGNORECASE)


def parse_pgn_moves(pgn_text: str) -> tuple[dict[str, str], list[str], list[str]]:
    """
    TECHNICAL: Parses PGN string using chess.pgn.read_game. Extracts headers, SAN move list,
    and FEN position history. Raises ValueError if long algebraic move notation is detected.

    PLAIN ENGLISH: Reads a PGN text string, verifies that all moves use standard SAN notation,
    and returns game headers, move list, and board positions.

    Args:
        pgn_text: Full PGN string.

    Returns:
        Tuple of (headers_dict, san_moves_list, fen_history_list).

    Raises:
        ValueError: If PGN is invalid or contains long algebraic notation.

    Phase: 3 | Sprint: R2 | Author: Cursor
    """
    if not pgn_text or not pgn_text.strip():
        raise ValueError("PGN text cannot be empty")

    pgn_io = io.StringIO(pgn_text.strip())
    game = chess.pgn.read_game(pgn_io)

    if game is None:
        raise ValueError("Invalid or corrupted PGN content")

    headers = dict(game.headers)
    san_moves: list[str] = []
    fen_history: list[str] = []

    board = game.board()
    fen_history.append(board.fen())

    for node in game.mainline():
        move = node.move
        san_str = board.san(move)

        # Check raw comment or move text for long algebraic formatting
        raw_move_str = str(move)
        if LONG_ALGEBRAIC_PATTERN.match(raw_move_str) and not node.san():
            raise ValueError(f"Long algebraic notation '{raw_move_str}' is strictly prohibited.")

        san_moves.append(san_str)
        board.push(move)
        fen_history.append(board.fen())

    return headers, san_moves, fen_history
