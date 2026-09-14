"""
Blind Spot SQLAlchemy and Pydantic models.

TECHNICAL: Defines the blind_spots table for storing statistical weakness patterns
correlated with position clusters, clock pressure, and error frequencies.

PLAIN ENGLISH: Models detected chess blind spots (e.g. blundering in low time).

Phase: 3 | Sprint: R2 | Author: Cursor
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict
from sqlalchemy import Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from backend.database import Base


class BlindSpotRecord(Base):
    """PostgreSQL blind spot weakness record."""

    __tablename__ = "blind_spots"
    __table_args__ = (
        Index("idx_blind_spots_user_id", "user_id"),
        Index("idx_blind_spots_pattern_id", "pattern_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    pattern_id: Mapped[str] = mapped_column(String(64), nullable=False)
    title: Mapped[str] = mapped_column(String(128), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    frequency_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    sample_fen: Mapped[str | None] = mapped_column(String(128), nullable=True)
    suggested_focus: Mapped[str | None] = mapped_column(String(128), nullable=True)


class BlindSpotResponse(BaseModel):
    """Pydantic schema representing a user blind spot pattern."""

    model_config = ConfigDict(from_attributes=True)

    patternId: str
    title: str
    description: str
    frequencyScore: float
    sampleFen: str | None = None
    suggestedFocusArea: str = "Tactical Awareness"
