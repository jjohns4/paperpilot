"""add embedding fields

Revision ID: 20260507000003
Revises: 20260506000002
Create Date: 2026-05-07 00:00:03
"""

from collections.abc import Sequence

from alembic import op
from pgvector.sqlalchemy import Vector
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "20260507000003"
down_revision: str | None = "20260506000002"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    """Enable pgvector and add embedding persistence fields."""

    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    op.add_column(
        "paper_chunks",
        sa.Column("embedding", Vector(1536), nullable=True),
    )
    op.add_column(
        "paper_chunks",
        sa.Column("embedded_at", sa.DateTime(timezone=True), nullable=True),
    )

    op.add_column(
        "papers",
        sa.Column(
            "embedding_status",
            sa.String(length=32),
            nullable=False,
            server_default=sa.text("'not_started'"),
        ),
    )
    op.add_column(
        "papers",
        sa.Column("embedding_error_message", sa.String(length=1024), nullable=True),
    )
    op.add_column(
        "papers",
        sa.Column("embedded_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_check_constraint(
        "papers_embedding_status_allowed",
        "papers",
        "embedding_status in ('not_started', 'embedding', 'ready', 'failed')",
    )


def downgrade() -> None:
    """Remove embedding persistence fields."""

    op.drop_constraint("papers_embedding_status_allowed", "papers", type_="check")
    op.drop_column("papers", "embedded_at")
    op.drop_column("papers", "embedding_error_message")
    op.drop_column("papers", "embedding_status")
    op.drop_column("paper_chunks", "embedded_at")
    op.drop_column("paper_chunks", "embedding")
