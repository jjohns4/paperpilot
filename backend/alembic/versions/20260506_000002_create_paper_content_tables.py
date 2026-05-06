"""create paper content tables

Revision ID: 20260506000002
Revises: 20260506000001
Create Date: 2026-05-06 00:00:02
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "20260506000002"
down_revision: str | None = "20260506000001"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    """Create parsed paper page and chunk tables."""

    op.create_table(
        "paper_pages",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("paper_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("page_number", sa.Integer(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("char_count", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(["paper_id"], ["papers.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_paper_pages"),
        sa.UniqueConstraint(
            "paper_id",
            "page_number",
            name="paper_pages_paper_id_page_number",
        ),
    )
    op.create_index("ix_paper_pages_paper_id", "paper_pages", ["paper_id"], unique=False)

    op.create_table(
        "paper_chunks",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("paper_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("page_start", sa.Integer(), nullable=False),
        sa.Column("page_end", sa.Integer(), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("section", sa.String(length=255), nullable=True),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("char_count", sa.Integer(), nullable=False),
        sa.Column("token_estimate", sa.Integer(), nullable=True),
        sa.Column("embedding_model", sa.String(length=255), nullable=True),
        sa.Column("parser_version", sa.String(length=64), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(["paper_id"], ["papers.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_paper_chunks"),
        sa.UniqueConstraint(
            "paper_id",
            "chunk_index",
            name="paper_chunks_paper_id_chunk_index",
        ),
    )
    op.create_index("ix_paper_chunks_paper_id", "paper_chunks", ["paper_id"], unique=False)


def downgrade() -> None:
    """Drop parsed paper page and chunk tables."""

    op.drop_index("ix_paper_chunks_paper_id", table_name="paper_chunks")
    op.drop_table("paper_chunks")
    op.drop_index("ix_paper_pages_paper_id", table_name="paper_pages")
    op.drop_table("paper_pages")
