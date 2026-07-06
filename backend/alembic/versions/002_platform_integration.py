"""Platform integration tables

Revision ID: 002_platform
Revises: 001_initial
Create Date: 2026-06-29
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "002_platform"
down_revision: Union[str, None] = "001_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("games", sa.Column("source_platform", sa.String(32), server_default="caissaminds"))
    op.add_column("games", sa.Column("external_id", sa.String(128), nullable=True))
    op.create_index("ix_games_source_platform", "games", ["source_platform"])
    op.create_index("ix_games_external_id", "games", ["external_id"])
    op.create_unique_constraint("uq_games_external_source", "games", ["external_id", "source_platform"])

    op.create_table(
        "platform_links",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("platform", sa.String(32), nullable=False),
        sa.Column("external_username", sa.String(128), nullable=False),
        sa.Column("access_token", sa.Text(), server_default=""),
        sa.Column("token_expiry", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_synced_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_game_id", sa.String(128), nullable=True),
        sa.Column("sync_enabled", sa.Boolean(), server_default="true"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("user_id", "platform", name="uq_user_platform"),
    )

    op.create_table(
        "external_db_connectors",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("label", sa.String(128), nullable=False),
        sa.Column("db_type", sa.String(32), nullable=False),
        sa.Column("connection_string", sa.Text(), nullable=False),
        sa.Column("field_mapping", postgresql.JSONB(), server_default="{}"),
        sa.Column("last_synced_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("sync_enabled", sa.Boolean(), server_default="false"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "import_jobs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("source", sa.String(128), nullable=False),
        sa.Column("status", sa.String(16), server_default="pending"),
        sa.Column("games_found", sa.Integer(), server_default="0"),
        sa.Column("games_imported", sa.Integer(), server_default="0"),
        sa.Column("games_skipped", sa.Integer(), server_default="0"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
    )

    op.create_table(
        "external_db_audit_log",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("connector_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("external_db_connectors.id", ondelete="CASCADE"), nullable=False),
        sa.Column("rows_fetched", sa.Integer(), server_default="0"),
        sa.Column("success", sa.Boolean(), server_default="false"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table("external_db_audit_log")
    op.drop_table("import_jobs")
    op.drop_table("external_db_connectors")
    op.drop_table("platform_links")
    op.drop_constraint("uq_games_external_source", "games", type_="unique")
    op.drop_index("ix_games_external_id", "games")
    op.drop_index("ix_games_source_platform", "games")
    op.drop_column("games", "external_id")
    op.drop_column("games", "source_platform")
