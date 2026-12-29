from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, Integer, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from itime.database import Base


class LearningCourse(Base):
    __tablename__ = "learning_courses"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    owner_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(120))
    subject: Mapped[str] = mapped_column(String(80))
    goal: Mapped[str] = mapped_column(String(1500))
    description: Mapped[str] = mapped_column(String(1500), default="")
    materials: Mapped[list] = mapped_column(JSONB, default=list)
    evidence: Mapped[list] = mapped_column(JSONB, default=list)
    version: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class LearningRun(Base):
    __tablename__ = "learning_runs"
    __table_args__ = (UniqueConstraint("owner_id", "request_id"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    owner_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    course_id: Mapped[UUID] = mapped_column(ForeignKey("learning_courses.id", ondelete="CASCADE"))
    request_id: Mapped[UUID]
    response_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("ai_conversation_messages.id", ondelete="SET NULL")
    )
    snapshot: Mapped[dict] = mapped_column(JSONB)
    feedback: Mapped[dict | None] = mapped_column(JSONB)
    focus_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("focus_sessions.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class CourseLink(Base):
    __tablename__ = "learning_course_links"
    series_id: Mapped[UUID] = mapped_column(
        ForeignKey("calendar_series.id", ondelete="CASCADE"), primary_key=True
    )
    course_id: Mapped[UUID] = mapped_column(
        ForeignKey("learning_courses.id", ondelete="CASCADE"), index=True
    )


class StudyLog(Base):
    __tablename__ = "learning_logs"
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    course_id: Mapped[UUID] = mapped_column(
        ForeignKey("learning_courses.id", ondelete="CASCADE"), index=True
    )
    run_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("learning_runs.id", ondelete="SET NULL"), unique=True
    )
    studied_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    detail: Mapped[dict] = mapped_column(JSONB)
    version: Mapped[int] = mapped_column(default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class StudyProject(Base):
    __tablename__ = "learning_projects"
    __table_args__ = (UniqueConstraint("owner_id", "request_id"),)
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    owner_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    request_id: Mapped[UUID]
    response_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("ai_conversation_messages.id", ondelete="SET NULL")
    )
    payload: Mapped[dict] = mapped_column(JSONB)
    plan: Mapped[dict | None] = mapped_column(JSONB(none_as_null=True))
    version: Mapped[int] = mapped_column(default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
