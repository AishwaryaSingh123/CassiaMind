"""
Targeted puzzle service.

TECHNICAL: Validates puzzle positions with python-chess and persists puzzle
records with comma-separated SAN solutions.

PLAIN ENGLISH: Creates and checks practice puzzles for a player's weak areas.
"""

from __future__ import annotations

import chess
from sqlalchemy.orm import Session

from backend.models.puzzle import PuzzleRecord


def create_puzzle(
    db: Session,
    user_id: int | None,
    fen: str,
    solution_san: list[str],
    rating: int = 1500,
    theme: str = "Tactical Awareness",
) -> PuzzleRecord:
    """
    TECHNICAL: Validates the FEN and SAN sequence against a chess board before
    inserting a PuzzleRecord.

    PLAIN ENGLISH: Saves a puzzle only when its position and answer are legal.
    """
    board = chess.Board(fen)
    for san in solution_san:
        board.push_san(san)
    puzzle = PuzzleRecord(
        user_id=user_id,
        fen=fen,
        solution_san=",".join(solution_san),
        rating=rating,
        theme=theme,
    )
    db.add(puzzle)
    db.commit()
    db.refresh(puzzle)
    return puzzle


def check_solution(puzzle: PuzzleRecord, move_san: str) -> bool:
    """
    TECHNICAL: Compares a submitted SAN move with the first stored solution
    move after validating it against the puzzle position.

    PLAIN ENGLISH: Checks whether the player's next move solves the puzzle.
    """
    board = chess.Board(puzzle.fen)
    try:
        expected = board.san(board.parse_san(puzzle.solution_san.split(",")[0]))
        submitted = board.san(board.parse_san(move_san))
    except ValueError:
        return False
    return submitted == expected


def get_puzzle(db: Session, puzzle_id: int) -> PuzzleRecord | None:
    """
    TECHNICAL: Retrieves one puzzle record by its indexed primary key.

    PLAIN ENGLISH: Finds a saved practice puzzle by ID.
    """
    return db.query(PuzzleRecord).filter(PuzzleRecord.id == puzzle_id).first()