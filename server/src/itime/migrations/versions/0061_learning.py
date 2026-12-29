"""Account-scoped courses and evidence-linked learning recommendations."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0061_learning"
down_revision = "0060_occurrence_batch_tool"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "learning_courses",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "owner_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("title", sa.String(120), nullable=False),
        sa.Column("subject", sa.String(80), nullable=False),
        sa.Column("goal", sa.String(1500), nullable=False),
        sa.Column("description", sa.String(1500), nullable=False),
        sa.Column("materials", postgresql.JSONB(), nullable=False),
        sa.Column("evidence", postgresql.JSONB(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index("ix_learning_courses_owner_id", "learning_courses", ["owner_id"])
    op.create_table(
        "learning_runs",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "owner_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column(
            "course_id",
            sa.Uuid(),
            sa.ForeignKey("learning_courses.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("request_id", sa.Uuid(), nullable=False),
        sa.Column(
            "response_id",
            sa.Uuid(),
            sa.ForeignKey("ai_conversation_messages.id", ondelete="SET NULL"),
        ),
        sa.Column("snapshot", postgresql.JSONB(), nullable=False),
        sa.Column("feedback", postgresql.JSONB()),
        sa.Column("focus_id", sa.Uuid(), sa.ForeignKey("focus_sessions.id", ondelete="SET NULL")),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.UniqueConstraint("owner_id", "request_id"),
    )
    op.create_index("ix_learning_runs_owner_id", "learning_runs", ["owner_id"])


def downgrade():
    op.drop_index("ix_learning_runs_owner_id", table_name="learning_runs")
    op.drop_table("learning_runs")
    op.drop_index("ix_learning_courses_owner_id", table_name="learning_courses")
    op.drop_table("learning_courses")
