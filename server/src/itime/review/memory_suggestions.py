"""On-demand patterns from completed sessions. Never persist or send unconfirmed insights."""

from collections import Counter
from datetime import datetime, timedelta
from statistics import median
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import select, union_all
from sqlalchemy.ext.asyncio import AsyncSession

from itime.calendar.models import UserTimeSettings
from itime.calendar.service import activity_day_at
from itime.execution.models import FocusSession
from itime.review.fact_service import activity_window
from itime.review.memory_service import matching_memory, memory_settings
from itime.review.personalization import topic_tags
from itime.tasks.models import Task, TaskOccurrenceState

PERIODS = (
    (4, 8, "清晨", "04:00–08:00"),
    (8, 12, "上午", "08:00–12:00"),
    (12, 14, "午间", "12:00–14:00"),
    (14, 18, "下午", "14:00–18:00"),
    (18, 22, "晚间", "18:00–22:00"),
    (22, 28, "夜间", "22:00–次日 04:00"),
)


def _period(instant: datetime, zone: ZoneInfo) -> tuple[str, str]:
    hour = (instant.astimezone(zone).hour - 4) % 24 + 4
    return next((label, span) for lower, upper, label, span in PERIODS if lower <= hour < upper)


def _common_period(instants: list[datetime], zone: ZoneInfo) -> tuple[str, str, int] | None:
    periods = [_period(instant, zone) for instant in instants]
    (label, span), count = Counter(periods).most_common(1)[0]
    days = {
        activity_day_at(instant, zone.key)
        for instant, period in zip(instants, periods, strict=True)
        if period[0] == label
    }
    if count / len(instants) >= 0.6 and len(days) >= 3:
        return label, span, count
    return None


async def _task_patterns(
    session: AsyncSession,
    owner_id: UUID,
    start: datetime,
    at: datetime,
    zone: ZoneInfo,
    covered: set[str],
) -> list[dict]:
    active = (Task.owner_id == owner_id, Task.deleted_at.is_(None), Task.purged_at.is_(None))
    completed = union_all(
        select(Task.completed_at, Task.title).where(*active, Task.completed_at.between(start, at)),
        select(TaskOccurrenceState.completed_at, Task.title)
        .join(Task, Task.id == TaskOccurrenceState.task_id)
        .where(
            *active,
            TaskOccurrenceState.owner_id == owner_id,
            TaskOccurrenceState.completed_at.between(start, at),
        ),
    ).subquery()
    rows = await session.execute(
        select(completed).order_by(completed.c.completed_at.desc(), completed.c.title).limit(400)
    )
    samples: dict[str, list[datetime]] = {}
    for instant, title in rows:
        tags = topic_tags(title)
        for category in ("学习", "运动", "工作", "生活"):
            if category in tags:
                samples.setdefault(category, []).append(instant)
                break
    suggestions = []
    for category, instants in samples.items():
        if category in covered or len(instants) < 5:
            continue
        period = _common_period(instants, zone)
        if not period:
            continue
        label, span, count = period
        content = f"安排{category}任务时，可以优先考虑{label}（{span}）。"
        if await matching_memory(session, owner_id, content):
            continue
        suggestions.append(
            {
                "kind": "preference",
                "title": f"{category}任务时段",
                "content": content,
                "tags": [category],
                "evidence": (
                    f"近 28 个活动日内，{len(instants)} 次{category}任务中有 {count} 次在{label}"
                    "标记完成。完成时间可能与实际执行时间不同。"
                ),
            }
        )
    return suggestions


async def memory_suggestions(session: AsyncSession, owner_id: UUID, at: datetime) -> dict:
    if not (await memory_settings(session, owner_id)).enabled:
        return {"items": [], "reason": "paused"}
    settings = await session.get(UserTimeSettings, owner_id)
    if settings is None:
        return {"items": [], "reason": "time_zone"}
    zone = ZoneInfo(settings.time_zone)
    first_day = activity_day_at(at, zone.key) - timedelta(days=27)
    start, _ = activity_window(first_day, zone.key)
    rows = (
        await session.execute(
            select(
                FocusSession.effective_started_at,
                FocusSession.effective_duration_seconds,
                FocusSession.title_snapshot,
            )
            .outerjoin(Task, Task.id == FocusSession.task_id)
            .where(
                FocusSession.owner_id == owner_id,
                FocusSession.status == "finished",
                FocusSession.effective_started_at >= start,
                FocusSession.effective_ended_at <= at,
                FocusSession.effective_duration_seconds.between(300, 10800),
                Task.deleted_at.is_(None),
                Task.purged_at.is_(None),
            )
            .order_by(FocusSession.effective_started_at.desc(), FocusSession.id)
            .limit(400)
        )
    ).all()
    items = []
    covered: set[str] = set()
    for category in ("学习", "运动", "专注"):
        if category == "专注" and covered:
            break
        sample = [
            (instant, seconds)
            for instant, seconds, title in rows
            if category == "专注" or category in topic_tags(title)
        ]
        days = {activity_day_at(instant, zone.key) for instant, _ in sample}
        if len(sample) < 5 or len(days) < 3:
            continue
        period = _common_period([instant for instant, _ in sample], zone)
        minutes = round(median(seconds for _, seconds in sample) / 60)
        consistent = sum(
            abs(seconds / 60 - minutes) <= max(5, minutes / 4) for _, seconds in sample
        )
        pattern = []
        evidence = f"近 28 个活动日内，{len(days)} 天共 {len(sample)} 次{category}记录"
        if period:
            label, span, count = period
            pattern.append(f"优先考虑{label}（{span}）")
            evidence += f"，其中 {count} 次在{label}开始"
        if consistent / len(sample) >= 0.7:
            pattern.append(f"每次约 {minutes} 分钟")
            evidence += f"，单次时长中位数为 {minutes} 分钟"
        if not pattern:
            continue
        covered.add(category)
        content = f"安排{category}时，" + "，".join(pattern) + "。"
        if not await matching_memory(session, owner_id, content):
            items.append(
                {
                    "kind": "preference",
                    "title": f"{category}节奏",
                    "content": content,
                    "tags": [category],
                    "evidence": evidence + "。",
                }
            )

    items.extend(await _task_patterns(session, owner_id, start, at, zone, covered))
    return {"items": items, "reason": "available" if items else "no_new_patterns"}
