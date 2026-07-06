import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    elo_rating: Mapped[int] = mapped_column(Integer, default=1200)
    subscription_tier: Mapped[str] = mapped_column(String(16), default="free", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    games_as_white: Mapped[list["Game"]] = relationship(back_populates="white", foreign_keys="Game.white_id")
    games_as_black: Mapped[list["Game"]] = relationship(back_populates="black", foreign_keys="Game.black_id")
    blunders: Mapped[list["Blunder"]] = relationship(back_populates="player")
    platform_links: Mapped[list["PlatformLink"]] = relationship(back_populates="user")
    db_connectors: Mapped[list["ExternalDBConnector"]] = relationship(back_populates="user")
    import_jobs: Mapped[list["ImportJob"]] = relationship(back_populates="user")
    coaching_profile: Mapped["CoachingProfile"] = relationship(back_populates="user", uselist=False)


class Game(Base):
    __tablename__ = "games"
    __table_args__ = (
        UniqueConstraint("external_id", "source_platform", name="uq_games_external_source"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    white_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))
    black_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))
    pgn: Mapped[str] = mapped_column(Text, default="")
    result: Mapped[str] = mapped_column(String(8), default="*")
    white_elo_delta: Mapped[int] = mapped_column(Integer, default=0)
    black_elo_delta: Mapped[int] = mapped_column(Integer, default=0)
    total_clock_white_ms: Mapped[int] = mapped_column(Integer, default=600000)
    total_clock_black_ms: Mapped[int] = mapped_column(Integer, default=600000)
    played_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    source_platform: Mapped[str] = mapped_column(String(32), default="caissaminds", index=True)
    external_id: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)

    white: Mapped["User"] = relationship(back_populates="games_as_white", foreign_keys=[white_id])
    black: Mapped["User"] = relationship(back_populates="games_as_black", foreign_keys=[black_id])
    blunders: Mapped[list["Blunder"]] = relationship(back_populates="game")
    analysis: Mapped["GameAnalysis"] = relationship(back_populates="game", uselist=False)


class Blunder(Base):
    __tablename__ = "blunders"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    game_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("games.id"))
    player_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))
    move_number: Mapped[int] = mapped_column(Integer)
    uci: Mapped[str] = mapped_column(String(8))
    fen_before: Mapped[str] = mapped_column(Text)
    eval_drop_centipawns: Mapped[int] = mapped_column(Integer)
    coaching_text: Mapped[str] = mapped_column(Text, default="")

    game: Mapped["Game"] = relationship(back_populates="blunders")
    player: Mapped["User"] = relationship(back_populates="blunders")


class PlatformLink(Base):
    __tablename__ = "platform_links"
    __table_args__ = (UniqueConstraint("user_id", "platform", name="uq_user_platform"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"))
    platform: Mapped[str] = mapped_column(String(32))
    external_username: Mapped[str] = mapped_column(String(128))
    access_token: Mapped[str] = mapped_column(Text, default="")
    token_expiry: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_game_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    sync_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    user: Mapped["User"] = relationship(back_populates="platform_links")


class ExternalDBConnector(Base):
    __tablename__ = "external_db_connectors"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"))
    label: Mapped[str] = mapped_column(String(128))
    db_type: Mapped[str] = mapped_column(String(32))
    connection_string: Mapped[str] = mapped_column(Text)
    field_mapping: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    sync_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    user: Mapped["User"] = relationship(back_populates="db_connectors")


class ImportJob(Base):
    __tablename__ = "import_jobs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"))
    source: Mapped[str] = mapped_column(String(128))
    status: Mapped[str] = mapped_column(String(16), default="pending")
    games_found: Mapped[int] = mapped_column(Integer, default=0)
    games_imported: Mapped[int] = mapped_column(Integer, default=0)
    games_skipped: Mapped[int] = mapped_column(Integer, default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped["User"] = relationship(back_populates="import_jobs")


class ExternalDBAuditLog(Base):
    __tablename__ = "external_db_audit_log"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    connector_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("external_db_connectors.id", ondelete="CASCADE")
    )
    rows_fetched: Mapped[int] = mapped_column(Integer, default=0)
    success: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class GameAnalysis(Base):
    __tablename__ = "game_analysis"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    game_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("games.id", ondelete="CASCADE"), unique=True)
    accuracy_white: Mapped[float] = mapped_column(Integer, default=0)
    accuracy_black: Mapped[float] = mapped_column(Integer, default=0)
    inaccuracies_white: Mapped[int] = mapped_column(Integer, default=0)
    inaccuracies_black: Mapped[int] = mapped_column(Integer, default=0)
    mistakes_white: Mapped[int] = mapped_column(Integer, default=0)
    mistakes_black: Mapped[int] = mapped_column(Integer, default=0)
    blunders_white: Mapped[int] = mapped_column(Integer, default=0)
    blunders_black: Mapped[int] = mapped_column(Integer, default=0)
    opening_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    game: Mapped["Game"] = relationship(back_populates="analysis")


class CoachingProfile(Base):
    __tablename__ = "coaching_profiles"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    archetype: Mapped[str] = mapped_column(String(64), default="Tactician")
    strengths: Mapped[list[str]] = mapped_column(JSONB, default=list)
    weaknesses: Mapped[list[str]] = mapped_column(JSONB, default=list)
    recommended_focus: Mapped[str] = mapped_column(Text, default="Play more games to generate an AI coaching profile.")
    last_updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    user: Mapped["User"] = relationship(back_populates="coaching_profile")

