"""
TECHNICAL: SQLAlchemy ORM model for per-game sensor data (face analysis stress/focus
           scores and eye-tracking gaze event counts) sent from the browser MediaPipe
           and WebGazer pipelines. Stored in PostgreSQL game_sensors table.
           Linked to the games table via game_id foreign key.

PLAIN ENGLISH: Saves the stress and focus scores the browser calculates from your
               face and eye movements during a game, so the AI coach can factor
               in how you felt while playing when giving feedback.

Phase: 3 | Sprint: R2 | Author: Cursor
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from backend.database.postgres import Base


class GameSensorRecord(Base):
    """
    TECHNICAL: ORM table row mapping one game's aggregated sensor readings to a
               game session. All numeric fields are nullable — sensors are optional.

    PLAIN ENGLISH: Stores optional biometric data for a single chess game.
    """

    __tablename__ = "game_sensors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    game_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("games.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # ── Face analysis (MediaPipe — computed in browser) ──────────────────────
    avg_stress_score: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        doc=(
            "TECHNICAL: Mean stress proxy (blink-rate derived) across game duration. "
            "Range 0.0–1.0. "
            "PLAIN ENGLISH: Average stress level for the whole game."
        ),
    )
    avg_focus_score: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        doc=(
            "TECHNICAL: Mean focus proxy (gaze stability derived) across game duration. "
            "Range 0.0–1.0. "
            "PLAIN ENGLISH: Average focus level for the whole game."
        ),
    )
    peak_stress_move: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        doc=(
            "TECHNICAL: Move number at which the highest stress score was recorded. "
            "PLAIN ENGLISH: The move where the player appeared most stressed."
        ),
    )

    # ── Eye tracking (WebGazer / Tobii — computed in browser) ────────────────
    gaze_events_total: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        doc=(
            "TECHNICAL: Total gaze sample events captured during the game. "
            "PLAIN ENGLISH: How many eye-position readings were recorded."
        ),
    )
    off_board_glances: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        doc=(
            "TECHNICAL: Count of gaze events that fell outside the board bounding box. "
            "PLAIN ENGLISH: How many times the player looked away from the board."
        ),
    )
    critical_sector_miss_rate: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        doc=(
            "TECHNICAL: Fraction of critical-sector alerts where gaze was not on the "
            "relevant board sector. Range 0.0–1.0. "
            "PLAIN ENGLISH: How often the player's eyes were NOT on the most important "
            "part of the board when it mattered."
        ),
    )

    # ── Metadata ─────────────────────────────────────────────────────────────
    tracking_mode: Mapped[str | None] = mapped_column(
        String(16),
        nullable=True,
        doc=(
            "TECHNICAL: Hardware mode used: 'tobii', 'webgazer', or None if disabled. "
            "PLAIN ENGLISH: Which eye-tracking technology captured the data."
        ),
    )
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
