"""create agent_tasks table

Revision ID: 20260513000008
Revises: 20260512000007
Create Date: 2026-05-13 00:00:08
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20260513000008"
down_revision: str | None = "20260512000007"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "agent_tasks",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("paper_id", sa.Uuid(), nullable=False),
        sa.Column("task_type", sa.String(64), nullable=False),
        sa.Column("status", sa.String(32), nullable=False, server_default="queued"),
        sa.Column("user_instruction", sa.Text(), nullable=True),
        sa.Column("input_json", postgresql.JSONB(), nullable=True),
        sa.Column("steps_json", postgresql.JSONB(), nullable=True),
        sa.Column("result_markdown", sa.Text(), nullable=True),
        sa.Column("citations_json", postgresql.JSONB(), nullable=True),
        sa.Column("provider", sa.String(64), nullable=True),
        sa.Column("model", sa.String(128), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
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
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["paper_id"],
            ["papers.id"],
            name=op.f("fk_agent_tasks_paper_id_papers"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_agent_tasks")),
        sa.CheckConstraint(
            "status IN ('queued', 'running', 'completed', 'failed')",
            name="agent_tasks_status_allowed",
        ),
    )
    op.create_index("ix_agent_tasks_paper_id", "agent_tasks", ["paper_id"])


def downgrade() -> None:
    op.drop_index("ix_agent_tasks_paper_id", table_name="agent_tasks")
    op.drop_table("agent_tasks")
