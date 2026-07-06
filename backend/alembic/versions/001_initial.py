"""Initial schema

Revision ID: 001_initial
Revises:
Create Date: 2026-06-29
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("username", sa.String(64), nullable=False, unique=True),
        sa.Column("email", sa.String(255), nullable=False, unique=True),
        sa.Column("hashed_password", sa.String(255), nullable=False),
        sa.Column("elo_rating", sa.Integer(), server_default="1200"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_users_username", "users", ["username"])
    op.create_index("ix_users_email", "users", ["email"])

    op.create_table(
        "games",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("white_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("black_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("pgn", sa.Text(), server_default=""),
        sa.Column("result", sa.String(8), server_default="*"),
        sa.Column("white_elo_delta", sa.Integer(), server_default="0"),
        sa.Column("black_elo_delta", sa.Integer(), server_default="0"),
        sa.Column("total_clock_white_ms", sa.Integer(), server_default="600000"),
        sa.Column("total_clock_black_ms", sa.Integer(), server_default="600000"),
        sa.Column("played_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "blunders",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("game_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("games.id"), nullable=False),
        sa.Column("player_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("move_number", sa.Integer(), nullable=False),
        sa.Column("uci", sa.String(8), nullable=False),
        sa.Column("fen_before", sa.Text(), nullable=False),
        sa.Column("eval_drop_centipawns", sa.Integer(), nullable=False),
        sa.Column("coaching_text", sa.Text(), server_default=""),
    )


def downgrade() -> None:
    op.drop_table("blunders")
    op.drop_table("games")
    op.drop_index("ix_users_email", "users")
    op.drop_index("ix_users_username", "users")
    op.drop_table("users")
