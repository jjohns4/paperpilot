"""create paper_notes table

Revision ID: 20260512000007
Revises: 20260510000006
Create Date: 2026-05-12 00:00:07
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "20260512000007"
down_revision: str | None = "20260510000006"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    """Create per-paper reading note storage."""

    op.create_table(
        "paper_notes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("paper_id", sa.Uuid(), nullable=False),
        sa.Column("content_markdown", sa.Text(), server_default=sa.text("''"), nullable=False),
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
        sa.ForeignKeyConstraint(
            ["paper_id"],
            ["papers.id"],
            ondelete="CASCADE",
            name=op.f("fk_paper_notes_paper_id_papers"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_paper_notes")),
        sa.UniqueConstraint("paper_id", name=op.f("uq_paper_notes_paper_id")),
    )


def downgrade() -> None:
    """Drop per-paper reading note storage."""

    op.drop_table("paper_notes")
