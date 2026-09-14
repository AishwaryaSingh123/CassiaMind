"""
Move record SQLAlchemy and Pydantic models.

TECHNICAL: Defines the moves table for storing per-move evaluation metrics,
SAN notation enforcement, clock times, and engine annotations.

PLAIN ENGLISH: Stores individual moves played during a game along with engine scores and clock times.

Phase: 3 | Sprint: R2 | Author: Cursor
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict
from sqlalchemy import Float, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from backend.database import Base


class MoveRecord(Base):
    """PostgreSQL move detail record enforcing SAN notation format."""

    __tablename__ = "moves"
    __table_args__ = (
        Index("idx_moves_game_id", "game_id"),
        Index("idx_moves_game_number", "game_id", "move_number"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    game_id: Mapped[int] = mapped_column(ForeignKey("games.id"), nullable=False)
    move_number: Mapped[int] = mapped_column(Integer, nullable=False)
    san: Mapped[str] = mapped_column(String(32), nullable=False)
    fen_before: Mapped[str] = mapped_column(String(128), nullable=False)
    fen_after: Mapped[str] = mapped_column(String(128), nullable=False)
    eval_cp: Mapped[int | None] = mapped_column(Integer, nullable=True)
    clock_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)


class MoveResponse(BaseModel):
    """Pydantic model representing move analysis data."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    game_id: int
    move_number: int
    san: str
    fen_before: str
    fen_after: str
    eval_cp: int | None
    clock_seconds: float | None
