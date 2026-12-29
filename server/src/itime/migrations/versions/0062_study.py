"""Per-course journals, timetable links and project drafts."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0062_study"
down_revision = "0061_learning"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "learning_course_links",
        sa.Column(
            "series_id",
            sa.Uuid(),
            sa.ForeignKey("calendar_series.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "course_id",
            sa.Uuid(),
            sa.ForeignKey("learning_courses.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
    )
    op.create_table(
        "learning_logs",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "course_id",
            sa.Uuid(),
            sa.ForeignKey("learning_courses.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column(
            "run_id", sa.Uuid(), sa.ForeignKey("learning_runs.id", ondelete="SET NULL"), unique=True
        ),
        sa.Column("studied_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("detail", JSONB(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.execute("""
        INSERT INTO learning_logs(id,course_id,run_id,studied_at,detail,version)
        SELECT gen_random_uuid(),course_id,id,(feedback->>'recorded_at')::timestamptz,
        jsonb_build_object('kind','自学','progress',feedback->>'title','notes',feedback->>'reflection',
          'seconds',feedback->'actual_seconds','difficulty',CASE WHEN feedback->>'outcome'='blocked'
          THEN feedback->>'reflection' ELSE '' END,'next_step','','mastery','','material',''),1
        FROM learning_runs WHERE feedback->>'recorded_at' IS NOT NULL
    """)
    op.create_table(
        "learning_projects",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "owner_id",
            sa.Uuid(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column("request_id", sa.Uuid(), nullable=False),
        sa.Column(
            "response_id",
            sa.Uuid(),
            sa.ForeignKey("ai_conversation_messages.id", ondelete="SET NULL"),
        ),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("plan", JSONB()),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.UniqueConstraint("owner_id", "request_id"),
    )


def downgrade():
    op.drop_table("learning_projects")
    op.drop_table("learning_logs")
    op.drop_table("learning_course_links")
