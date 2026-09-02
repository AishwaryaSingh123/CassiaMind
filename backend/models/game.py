"""
Game SQLAlchemy and Pydantic models.

TECHNICAL: Defines the games table with indexed user_id and platform columns
for per-user game listing and import deduplication.

PLAIN ENGLISH: Describes how imported chess games are stored and linked to
each player's account.

Phase: 3 | Sprint: 9 | Author: Cursor
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from backend.database import Base


class Game(Base):
    """PostgreSQL chess game record."""

    __tablename__ = "games"
    __table_args__ = (
        Index("idx_games_user_id", "user_id"),
        Index("idx_games_platform_external_id", "platform", "external_id"),
        Index("idx_games_played_at", "played_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    platform: Mapped[str] = mapped_column(String(32), nullable=False)
    external_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    pgn: Mapped[str] = mapped_column(Text, nullable=False)
    white_player: Mapped[str | None] = mapped_column(String(128), nullable=True)
    black_player: Mapped[str | None] = mapped_column(String(128), nullable=True)
    result: Mapped[str | None] = mapped_column(String(16), nullable=True)
    played_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )


class GameSummaryResponse(BaseModel):
    """Compact game metadata returned in list endpoints."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    platform: str
    external_id: str | None
    white_player: str | None
    black_player: str | None
    result: str | None
    played_at: datetime | None
    created_at: datetime


class GameListResponse(BaseModel):
    """Paginated list wrapper for stored games."""

    games: list[GameSummaryResponse]
    total: int = Field(ge=0)
