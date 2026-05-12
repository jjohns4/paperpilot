"""create paper_qa_interactions table

Revision ID: 20260510000006
Revises: 20260510000005
Create Date: 2026-05-10 00:00:06
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "20260510000006"
down_revision: str | None = "20260510000005"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    """Create persisted QA history storage per paper."""

    op.create_table(
        "paper_qa_interactions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("paper_id", sa.Uuid(), nullable=False),
        sa.Column("question", sa.Text(), nullable=False),
        sa.Column("answer", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("error_code", sa.String(length=128), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column(
            "citations_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.Column(
            "evidence_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "status in ('answered', 'unsupported', 'failed')",
            name="paper_qa_interactions_status_allowed",
        ),
        sa.ForeignKeyConstraint(
            ["paper_id"],
            ["papers.id"],
            ondelete="CASCADE",
            name=op.f("fk_paper_qa_interactions_paper_id_papers"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_paper_qa_interactions")),
    )
    op.create_index(
        op.f("ix_paper_qa_interactions_paper_id"),
        "paper_qa_interactions",
        ["paper_id"],
        unique=False,
    )


def downgrade() -> None:
    """Drop persisted QA history storage."""

    op.drop_index(op.f("ix_paper_qa_interactions_paper_id"), table_name="paper_qa_interactions")
    op.drop_table("paper_qa_interactions")
