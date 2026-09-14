"""
Puzzle SQLAlchemy and Pydantic models.

TECHNICAL: Defines the puzzles table for storing targeted tactical puzzles
generated from detected user blind spots.

PLAIN ENGLISH: Models tactics puzzles tailored to fix specific player weaknesses.

Phase: 3 | Sprint: R2 | Author: Cursor
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from backend.database import Base


class PuzzleRecord(Base):
    """PostgreSQL puzzle bank record."""

    __tablename__ = "puzzles"
    __table_args__ = (
        Index("idx_puzzles_user_id", "user_id"),
        Index("idx_puzzles_theme", "theme"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    fen: Mapped[str] = mapped_column(String(128), nullable=False)
    solution_san: Mapped[str] = mapped_column(Text, nullable=False)  # Comma-separated SAN moves
    rating: Mapped[int] = mapped_column(Integer, default=1500, nullable=False)
    theme: Mapped[str] = mapped_column(String(64), nullable=False)


class PuzzleResponse(BaseModel):
    """Pydantic model representing a puzzle presented to the user."""

    model_config = ConfigDict(from_attributes=True)

    puzzleId: str
    fen: str
    solutionSAN: list[str]
    rating: int
    theme: str


class PuzzleSolveRequest(BaseModel):
    """Payload for submitting a puzzle solution move in SAN."""

    moveSAN: str = Field(min_length=1)


class PuzzleSolveResponse(BaseModel):
    """Response returned after submitting a puzzle attempt."""

    correct: bool
    explanation: str
    newRating: int | None = None
