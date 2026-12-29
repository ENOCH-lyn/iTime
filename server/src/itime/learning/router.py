import asyncio
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter, File, Form, Request, UploadFile
from sqlalchemy import select

from itime.ai.conversation_models import Conversation
from itime.ai.conversation_service import enqueue_message
from itime.ai.document_service import MAX_DOCUMENT_BYTES, extract_document
from itime.auth.security import now
from itime.auth.session import authorized, check_ai_access
from itime.errors import AppError
from itime.execution.models import FocusSession
from itime.execution.schemas import FocusStartInput
from itime.execution.service import start_focus
from itime.learning.engine import learning_engine as engine
from itime.learning.journal import entries, progress
from itime.learning.models import LearningCourse, LearningRun, StudyLog
from itime.learning.schemas import (
    CourseInput,
    FeedbackInput,
    GenerateInput,
    StartInput,
    UpdateCourse,
)
from itime.learning.service import course_for, course_result, run_for, run_result, version_check
from itime.tasks.service import replay_operation, save_operation

router = APIRouter(prefix="/api/v1/learning", tags=["个性化学习推荐"])


@router.get("/courses")
async def courses(request: Request):
    async with authorized(request) as who:
        module = engine()
        rows = await who.session.scalars(
            select(LearningCourse)
            .where(LearningCourse.owner_id == who.user.id)
            .order_by(LearningCourse.created_at)
        )
        return {"items": [course_result(c, module) for c in rows]}


@router.post("/courses")
async def create_course(data: CourseInput, request: Request):
    async with authorized(request, write=True) as who:
        module = engine()
        scope = "learning.course.create"
        replay = await replay_operation(who.session, who.user.id, data.operation_id, scope, data)
        if replay is not None:
            return replay
        course = LearningCourse(owner_id=who.user.id, **data.model_dump(exclude={"operation_id"}))
        who.session.add(course)
        await who.session.flush()
        result = course_result(course, module)
        save_operation(who.session, who.user.id, data.operation_id, scope, data, result)
        return result


@router.patch("/courses/{course_id}")
async def update_course(course_id: UUID, data: UpdateCourse, request: Request):
    async with authorized(request, write=True) as who:
        scope = f"learning.course.update:{course_id}"
        replay = await replay_operation(who.session, who.user.id, data.operation_id, scope, data)
        if replay is not None:
            return replay
        course = await course_for(who.session, who.user.id, course_id)
        version_check(course, data.expected_version)
        for field in ("title", "subject", "goal", "description"):
            setattr(course, field, getattr(data, field))
        course.version += 1
        result = course_result(course, engine())
        save_operation(who.session, who.user.id, data.operation_id, scope, data, result)
        return result


@router.post("/courses/{course_id}/materials")
async def material(
    course_id: UUID,
    request: Request,
    document: Annotated[UploadFile, File()],
    expected_version: Annotated[int, Form(ge=1)],
):
    async with authorized(request) as who:
        await course_for(who.session, who.user.id, course_id)
    raw = await document.read(MAX_DOCUMENT_BYTES + 1)
    await document.close()
    name, text, truncated = await asyncio.to_thread(extract_document, document.filename or "", raw)
    chunks = await asyncio.to_thread(engine().prepare_material, name, text)
    async with authorized(request, write=True) as who:
        course = await course_for(who.session, who.user.id, course_id)
        version_check(course, expected_version)
        if any(m["chunks"] == chunks for m in course.materials):
            return course_result(course, engine())
        if len(course.materials) >= 20:
            raise AppError("learning_material_limit", "每门课程最多 20 份资料。", status=422)
        course.materials = [
            *course.materials,
            {
                "id": str(uuid4()),
                "title": name,
                "characters": len(text),
                "truncated": truncated,
                "chunks": chunks,
            },
        ]
        course.version += 1
        return course_result(course, engine())


@router.delete("/courses/{course_id}/materials/{material_id}")
async def remove_material(
    course_id: UUID, material_id: UUID, request: Request, expected_version: int
):
    async with authorized(request, write=True) as who:
        course = await course_for(who.session, who.user.id, course_id)
        version_check(course, expected_version)
        course.materials = [m for m in course.materials if m["id"] != str(material_id)]
        course.version += 1
        return course_result(course, engine())


@router.get("/courses/{course_id}/history")
async def history(course_id: UUID, request: Request):
    async with authorized(request) as who:
        await course_for(who.session, who.user.id, course_id)
        rows = await who.session.scalars(
            select(LearningRun)
            .where(LearningRun.owner_id == who.user.id, LearningRun.course_id == course_id)
            .order_by(LearningRun.created_at.desc())
            .limit(20)
        )
        return {"items": [await run_result(who.session, row, engine()) for row in rows]}


@router.get("/courses/{course_id}/export")
async def export_course(course_id: UUID, request: Request):
    async with authorized(request) as who:
        course = await course_for(who.session, who.user.id, course_id)
        return {
            **course_result(course, engine()),
            "source_materials": course.materials,
            "logs": await entries(who.session, who.user.id, course_id),
        }


@router.post("/courses/{course_id}/recommend")
async def recommend(course_id: UUID, data: GenerateInput, request: Request):
    async with authorized(request, write=True) as who:
        check_ai_access(who.user)
        existing = await who.session.scalar(
            select(LearningRun).where(
                LearningRun.owner_id == who.user.id, LearningRun.request_id == data.operation_id
            )
        )
        if existing:
            if existing.course_id != course_id or existing.snapshot["request"] != data.model_dump(
                mode="json"
            ):
                raise AppError("operation_conflict", "此操作编号已用于另一请求。", status=409)
            return await run_result(who.session, existing, engine())
        course = await course_for(who.session, who.user.id, course_id)
        version_check(course, data.expected_version)
        module = engine()
        logs = await entries(who.session, who.user.id, course_id)
        latest = logs[0] if logs else {}
        query = " ".join(
            [
                data.question,
                latest.get("next_step", "")[:200],
                latest.get("progress", "")[:200],
                course.goal[:300],
            ]
        )
        chunks = [c for m in course.materials for c in m["chunks"]]
        sources = module.retrieve(chunks, query) or chunks[:3]
        if not sources:
            raise AppError(
                "learning_no_sources", "没有找到相关原文，请上传资料或调整学习目标。", status=422
            )
        context = {k: getattr(course, k) for k in ("title", "subject", "goal", "description")}
        context["evidence"] = course.evidence
        context["question"] = data.question
        context["progress"] = progress(logs)
        context["logs"] = [
            {
                k: str(x.get(k, ""))[:160]
                for k in ("studied_at", "kind", "progress", "mastery", "next_step", "notes")
            }
            for x in logs[:3]
        ]
        for n in range(len(sources), 0, -1):
            prompt = module.build_prompt(context, sources[:n], data.minutes, data.attention)
            if len(prompt) <= 12000:
                sources = sources[:n]
                break
        else:
            raise AppError("learning_context_limit", "内容较长，请缩短课程描述或问题。", status=422)
        conversation = Conversation(
            owner_id=who.user.id, title=f"学习推荐 · {course.title}"[:120], title_source="user"
        )
        who.session.add(conversation)
        await who.session.flush()
        result = await enqueue_message(
            who.session,
            who.user.id,
            conversation.id,
            operation_id=data.operation_id,
            expected_version=conversation.version,
            content=prompt,
            operation_data=data,
            timeout_seconds=request.app.state.settings.ai_job_timeout_seconds,
            response_mode="text",
            capture_memory=False,
        )
        run = LearningRun(
            owner_id=who.user.id,
            course_id=course_id,
            request_id=data.operation_id,
            response_id=UUID(str(result["messages"][-1]["id"])),
            snapshot={
                "sources": sources,
                "minutes": data.minutes,
                "request": data.model_dump(mode="json"),
                "course_version": course.version,
            },
        )
        who.session.add(run)
        await who.session.flush()
        return await run_result(who.session, run, module)


@router.get("/runs/{run_id}")
async def read_run(run_id: UUID, request: Request):
    async with authorized(request) as who:
        run = await run_for(who.session, who.user.id, run_id)
        result = await run_result(who.session, run, engine())
        if run.focus_id:
            focus = await who.session.get(FocusSession, run.focus_id)
            result["focus_status"] = focus.status if focus else None
            result["elapsed_seconds"] = focus.accumulated_seconds if focus else 0
        return result


@router.post("/runs/{run_id}/start")
async def start(run_id: UUID, data: StartInput, request: Request):
    async with authorized(request, write=True) as who:
        run = await run_for(who.session, who.user.id, run_id)
        if run.focus_id:
            return {"focus_id": str(run.focus_id)}
        result = await run_result(who.session, run, engine())
        if result["status"] != "complete" or run.feedback:
            raise AppError("learning_not_ready", "当前推荐不能开始执行。", status=409)
        course = await course_for(who.session, who.user.id, run.course_id)
        if course.version != run.snapshot["course_version"]:
            raise AppError("learning_changed", "课程或学习记录已更新，请重新推荐。", status=409)
        rec = result["recommendation"]
        run.snapshot = {**run.snapshot, "recommendation": rec}
        focus = await start_focus(
            who.session,
            who.user.id,
            FocusStartInput(
                operation_id=data.operation_id,
                title=rec["title"],
                mode="countdown",
                target_seconds=rec["minutes"] * 60,
            ),
            current_time=now(),
        )
        run.focus_id = UUID(str(focus["focus"]["id"]))
        return {"focus_id": str(run.focus_id)}


@router.post("/runs/{run_id}/feedback")
async def feedback(run_id: UUID, data: FeedbackInput, request: Request):
    async with authorized(request, write=True) as who:
        run = await run_for(who.session, who.user.id, run_id)
        if run.feedback:
            if run.feedback["operation_id"] != str(data.operation_id):
                raise AppError(
                    "learning_already_recorded", "这次学习已记录，不能重复计数。", status=409
                )
            if any(
                run.feedback.get(key, "") != getattr(data, key)
                for key in ("outcome", "reflection", "progress", "next_step")
            ):
                raise AppError(
                    "operation_conflict", "反馈已保存，请勿复用编号修改内容。", status=409
                )
            return run.feedback
        result = await run_result(who.session, run, engine())
        if result["status"] != "complete":
            raise AppError("learning_not_ready", "推荐尚不可用。", status=409)
        run.snapshot = {**run.snapshot, "recommendation": result["recommendation"]}
        elapsed = None
        focus = None
        if run.focus_id:
            focus = await who.session.get(FocusSession, run.focus_id)
            if focus and focus.status in ("running", "paused"):
                raise AppError(
                    "learning_focus_active", "请先结束本次计时，再记录反馈。", status=409
                )
            elapsed = focus.effective_duration_seconds if focus else None
        course = await course_for(who.session, who.user.id, run.course_id)
        evidence = {
            **data.model_dump(mode="json"),
            "run_id": str(run.id),
            "recorded_at": now().isoformat(),
            "actual_seconds": elapsed,
            "title": result["recommendation"]["title"],
            "planned_minutes": run.snapshot["minutes"],
            "attention": run.snapshot["request"]["attention"],
        }
        who.session.add(
            StudyLog(
                course_id=course.id,
                run_id=run.id,
                studied_at=focus.effective_started_at
                if run.focus_id and focus and focus.effective_started_at
                else now(),
                detail=dict(
                    kind="自学",
                    progress=data.progress.strip() or evidence["title"],
                    notes=data.reflection,
                    difficulty=data.reflection if data.outcome == "blocked" else "",
                    next_step=data.next_step,
                    mastery="",
                    material="",
                    seconds=elapsed,
                ),
            )
        )
        run.feedback = evidence
        course.evidence = [*course.evidence, evidence]
        course.version += 1
        return evidence
