"""create paper_maps table

Revision ID: 20260507000004
Revises: 20260507000003
Create Date: 2026-05-07 00:00:04
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "20260507000004"
down_revision: str | None = "20260507000003"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    """Create persisted Paper Map storage."""

    op.create_table(
        "paper_maps",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("paper_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("map_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "retrieval_trace_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.Column("provider", sa.String(length=64), nullable=False),
        sa.Column("model", sa.String(length=255), nullable=True),
        sa.Column("error_message", sa.String(length=1024), nullable=True),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "status in ('generated', 'failed')",
            name="paper_maps_status_allowed",
        ),
        sa.ForeignKeyConstraint(
            ["paper_id"],
            ["papers.id"],
            ondelete="CASCADE",
            name=op.f("fk_paper_maps_paper_id_papers"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_paper_maps")),
        sa.UniqueConstraint("paper_id", name=op.f("uq_paper_maps_paper_id")),
    )


def downgrade() -> None:
    """Drop persisted Paper Map storage."""

    op.drop_table("paper_maps")
