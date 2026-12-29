from uuid import UUID

from sqlalchemy import select

from itime.ai.conversation_models import ConversationMessage
from itime.errors import AppError
from itime.learning.models import LearningCourse, LearningRun


async def course_for(session, owner, key):
    course = await session.scalar(
        select(LearningCourse)
        .where(LearningCourse.id == key, LearningCourse.owner_id == owner)
        .with_for_update()
    )
    if course is None:
        raise AppError("learning_course_missing", "找不到这门课程。", status=404)
    return course


async def run_for(session, owner, key):
    run = await session.scalar(
        select(LearningRun)
        .where(LearningRun.id == key, LearningRun.owner_id == owner)
        .with_for_update()
    )
    if run is None:
        raise AppError("learning_run_missing", "找不到学习记录。", status=404)
    return run


def version_check(course, version):
    if course.version != version:
        raise AppError("version_conflict", "课程已更新，请刷新后重试。", status=409)


def course_result(course, engine):
    return {
        "id": str(course.id),
        "title": course.title,
        "subject": course.subject,
        "goal": course.goal,
        "description": course.description,
        "version": course.version,
        "materials": [
            {
                "id": m["id"],
                "title": m["title"],
                "characters": m["characters"],
                "truncated": m["truncated"],
            }
            for m in course.materials
        ],
        "profile": engine.profile(course.evidence),
        "evidence": course.evidence[-20:],
    }


async def run_result(session, run, engine):
    message = await session.scalar(
        select(ConversationMessage).where(
            ConversationMessage.id == run.response_id, ConversationMessage.owner_id == run.owner_id
        )
    )
    status = (
        "complete"
        if run.snapshot.get("recommendation")
        else message.status
        if message
        else "expired"
    )
    recommendation = run.snapshot.get("recommendation")
    error = None
    if status == "complete" and recommendation is None:
        try:
            recommendation = engine.validate_recommendation(
                message.content, run.snapshot["sources"], run.snapshot["minutes"]
            )
        except (ValueError, TypeError, KeyError):
            status = "invalid"
            error = "推荐未通过时间或原文引用检查，请重新推荐。"
    if status in {"failed", "timed_out", "cancelled", "expired"}:
        error = "推荐生成未完成，可查看 AI 对话中的详情后重试。"
    return {
        "id": str(run.id),
        "course_id": str(run.course_id),
        "status": status,
        "recommendation": recommendation,
        "error": error,
        "sources": run.snapshot["sources"],
        "minutes": run.snapshot["minutes"],
        "feedback": run.feedback,
        "focus_id": str(run.focus_id) if run.focus_id else None,
        "conversation_id": str(message.conversation_id) if message else None,
    }


def uuid_text(value):
    return str(value) if isinstance(value, UUID) else value
