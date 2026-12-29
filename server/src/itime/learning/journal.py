"""Timetable links and dated, independently editable progress entries."""

from datetime import datetime, timedelta
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Request
from pydantic import AwareDatetime, Field, field_validator
from sqlalchemy import select

from itime.auth.security import now
from itime.auth.session import authorized
from itime.calendar.models import AcademicTerm, CalendarSeries
from itime.errors import AppError
from itime.learning.models import CourseLink, LearningCourse, StudyLog
from itime.learning.service import course_for
from itime.schemas import Input, OperationInput, clean_required
from itime.tasks.service import replay_operation, save_operation

router = APIRouter(prefix="/api/v1/learning")


class LinkGroup(Input):
    series_ids: list[UUID] = Field(min_length=1, max_length=100)
    course_id: UUID | None = None


class Selection(OperationInput):
    groups: list[LinkGroup] = Field(min_length=1, max_length=100)


def timetable(owner):
    return (
        select(CalendarSeries, AcademicTerm.name, CourseLink.course_id)
        .join(AcademicTerm, AcademicTerm.id == CalendarSeries.term_id)
        .outerjoin(CourseLink, CourseLink.series_id == CalendarSeries.id)
        .where(
            CalendarSeries.owner_id == owner,
            AcademicTerm.owner_id == owner,
            CalendarSeries.kind == "course",
            CalendarSeries.deleted_at.is_(None),
            CalendarSeries.purged_at.is_(None),
        )
        .order_by(AcademicTerm.start_date.desc(), CalendarSeries.name, CalendarSeries.id)
    )


@router.get("/timetable")
async def choices(request: Request):
    async with authorized(request) as who:
        rows = await who.session.execute(timetable(who.user.id))
        return {
            "items": [
                dict(
                    id=s.id,
                    term_id=s.term_id,
                    term=term,
                    title=s.name,
                    teacher=s.teacher,
                    weekdays=s.recurrence_weekdays,
                    weeks=s.course_week_numbers,
                    time=f"第{s.start_period_number}–{s.end_period_number}节"
                    if s.start_period_number
                    else s.starts_at.strftime("%H:%M"),
                    location=s.location,
                    course_id=cid,
                )
                for s, term, cid in rows
            ]
        }


@router.post("/timetable")
async def link(data: Selection, request: Request):
    async with authorized(request, write=True) as who:
        session, owner = who.session, who.user.id
        scope = "learning.link"
        replay = await replay_operation(session, owner, data.operation_id, scope, data)
        if replay is not None:
            return replay
        ids = [sid for g in data.groups for sid in g.series_ids]
        if len(ids) != len(set(ids)) or len(ids) > 500:
            raise AppError("invalid_links", "请检查选择的课程是否重复或过多。", status=422)
        rows = await session.scalars(
            timetable(owner).where(CalendarSeries.id.in_(ids)).with_for_update(of=CalendarSeries)
        )
        series = {s.id: s for s in rows}
        if len(series) != len(ids):
            raise AppError("course_missing", "课表已变化，请重新选择。", status=409)
        if await session.scalar(select(CourseLink.series_id).where(CourseLink.series_id.in_(ids))):
            raise AppError("already_linked", "部分安排已关联，请刷新课表。", status=409)
        result = {"ids": []}
        for g in data.groups:
            s = series[g.series_ids[0]]
            if g.course_id:
                c = await course_for(session, owner, g.course_id)
            else:
                c = LearningCourse(
                    owner_id=owner,
                    title=s.name[:120],
                    subject=s.name[:80],
                    goal=f"跟进《{s.name}》课堂进度，复习重点并解决疑问。",
                )
                session.add(c)
                await session.flush()
            session.add_all([CourseLink(series_id=sid, course_id=c.id) for sid in g.series_ids])
            result["ids"].append(str(c.id))
        save_operation(session, owner, data.operation_id, scope, data, result)
        return result


@router.delete("/timetable/{series_id}")
async def unlink(series_id: UUID, course_id: UUID, request: Request):
    async with authorized(request, write=True) as who:
        await course_for(who.session, who.user.id, course_id)
        row = await who.session.get(CourseLink, series_id, with_for_update=True)
        if row and row.course_id == course_id:
            await who.session.delete(row)
        return {"ok": True}


class Entry(OperationInput):
    studied_at: AwareDatetime
    kind: Literal["上课", "自学", "复习", "实验", "练习", "其他"] = "自学"
    progress: str = Field(min_length=1, max_length=1500)
    seconds: int | None = Field(default=None, ge=0, le=86400)
    mastery: Literal["", "没理解", "部分理解", "基本理解", "已掌握"] = ""
    notes: str = Field(default="", max_length=2000)
    difficulty: str = Field(default="", max_length=1500)
    next_step: str = Field(default="", max_length=1500)
    material: str = Field(default="", max_length=300)
    resolved: bool = False
    _clean = field_validator("progress")(clean_required)

    @field_validator("studied_at")
    @classmethod
    def past(cls, v: datetime):
        if v > now() + timedelta(minutes=1):
            raise ValueError("学习时间不能是未来")
        return v


class EditEntry(Entry):
    expected_version: int = Field(ge=1)


def entry_result(row):
    return {
        **row.detail,
        "id": str(row.id),
        "course_id": str(row.course_id),
        "run_id": str(row.run_id) if row.run_id else None,
        "studied_at": row.studied_at.isoformat(),
        "version": row.version,
    }


async def entries(session, owner, cid=None):
    q = select(StudyLog).join(LearningCourse).where(LearningCourse.owner_id == owner)
    if cid:
        q = q.where(StudyLog.course_id == cid)
    rows = await session.scalars(
        q.order_by(StudyLog.studied_at.desc(), StudyLog.created_at.desc(), StudyLog.id.desc())
    )
    return [entry_result(x) for x in rows]


def progress(items):
    result = {}
    for x in items:
        key = "class" if x["kind"] == "上课" else "personal"
        result.setdefault(key, x["progress"][:300])
        if x.get("mastery") == "已掌握":
            result.setdefault("mastered", x["progress"][:300])
        if len(result) == 3:
            break
    result["unresolved"] = [
        x["difficulty"][:180] for x in items if x.get("difficulty") and not x.get("resolved")
    ][:5]
    return result


@router.get("/logs")
async def list_logs(request: Request, course_id: UUID | None = None):
    async with authorized(request) as who:
        return {"items": await entries(who.session, who.user.id, course_id)}


async def owned_log(session, cid, lid, version):
    row = await session.get(StudyLog, lid, with_for_update=True)
    if not row or row.course_id != cid:
        raise AppError("log_missing", "找不到这条日志。", status=404)
    if row.version != version:
        raise AppError("log_changed", "日志已更新，请刷新后重试。", status=409)
    return row


async def persist(request, cid, data, lid=None):
    async with authorized(request, write=True) as who:
        session, owner = who.session, who.user.id
        scope = f"learning.log:{cid}:{lid}"
        replay = await replay_operation(session, owner, data.operation_id, scope, data)
        if replay is not None:
            return replay
        course = await course_for(session, owner, cid)
        if lid:
            row = await owned_log(session, cid, lid, data.expected_version)
            row.version += 1
        else:
            row = StudyLog(course_id=cid)
            session.add(row)
        row.studied_at = data.studied_at
        row.detail = data.model_dump(exclude={"operation_id", "studied_at", "expected_version"})
        course.version += 1
        await session.flush()
        result = entry_result(row)
        save_operation(session, owner, data.operation_id, scope, data, result)
        return result


@router.post("/courses/{cid}/logs")
async def create_entry(cid: UUID, data: Entry, request: Request):
    return await persist(request, cid, data)


@router.patch("/courses/{cid}/logs/{lid}")
async def edit_entry(cid: UUID, lid: UUID, data: EditEntry, request: Request):
    return await persist(request, cid, data, lid)


@router.delete("/courses/{cid}/logs/{lid}")
async def remove_entry(cid: UUID, lid: UUID, expected_version: int, request: Request):
    async with authorized(request, write=True) as who:
        course = await course_for(who.session, who.user.id, cid)
        row = await owned_log(who.session, cid, lid, expected_version)
        await who.session.delete(row)
        course.version += 1
        return {"ok": True}
