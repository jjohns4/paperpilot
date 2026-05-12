"""add paper embedding provenance

Revision ID: 20260510000005
Revises: 20260507000004
Create Date: 2026-05-10 00:00:05
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "20260510000005"
down_revision: str | None = "20260507000004"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    """Add paper-level embedding provenance fields."""

    op.add_column(
        "papers",
        sa.Column("embedding_provider", sa.String(length=64), nullable=True),
    )
    op.add_column(
        "papers",
        sa.Column("embedding_model", sa.String(length=255), nullable=True),
    )


def downgrade() -> None:
    """Remove paper-level embedding provenance fields."""

    op.drop_column("papers", "embedding_model")
    op.drop_column("papers", "embedding_provider")
