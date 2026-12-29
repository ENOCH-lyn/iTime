import json
from uuid import uuid4

import pytest

from itime.learning.engine import learning_engine
from tests.test_tasks import browser, create_account


def test_shared_kernel_rejects_fabricated_source():
    module = learning_engine()
    sources = module.prepare_material("阅读.txt", "先定位关键词，再核对同义替换。")
    assert module.retrieve(sources, "定位")
    data = {
        "title": "核对",
        "reason": "练习定位",
        "done_when": "一组表达",
        "steps": ["核对原文"],
        "minutes": 10,
        "source_id": sources[0]["source_id"],
        "quote": "凭空编造",
    }
    with pytest.raises(ValueError, match="引用"):
        module.validate_recommendation(json.dumps(data), sources, 25)
    data["quote"] = "定位关键词"
    assert module.validate_recommendation(json.dumps(data), sources, 25)["minutes"] == 10
    data["minutes"] = 60
    with pytest.raises(ValueError, match="时间"):
        module.validate_recommendation(json.dumps(data), sources, 25)


def test_courses_isolation_upload_versions_and_export(live_server, database_url):
    with browser(live_server) as first, browser(live_server) as second:
        create_account(first, database_url)
        create_account(second, database_url)
        payload = {
            "operation_id": str(uuid4()),
            "title": "六级",
            "subject": "英语",
            "goal": "阅读定位",
            "description": "定位慢",
        }
        created = first.post("/api/v1/learning/courses", json=payload)
        assert created.status_code == 200, created.text
        course = created.json()
        assert first.post("/api/v1/learning/courses", json=payload).json()["id"] == course["id"]
        assert second.get("/api/v1/learning/courses").json()["items"] == []
        path = "/api/v1/learning/courses/" + course["id"]
        stolen = second.get(path + "/export")
        assert stolen.status_code == 404, stolen.text
        response = first.post(
            path + "/materials",
            data={"expected_version": course["version"]},
            files={"document": ("reading.txt", b"reading keywords", "text/plain")},
        )
        assert response.status_code == 200, response.text
        changed = response.json()
        assert changed["version"] == 2
        conflict = first.post(
            path + "/materials",
            data={"expected_version": course["version"]},
            files={"document": ("reading.txt", b"new version", "text/plain")},
        )
        assert conflict.status_code == 409
        export = first.get(path + "/export").json()
        assert export["source_materials"][0]["chunks"][0]["excerpt"] == "reading keywords"
        assert len(export["materials"]) == 1
        csrf = first.headers.pop("x-csrf-token")
        denied = first.post(
            path + "/recommend", json={"operation_id": str(uuid4()), "expected_version": 2}
        )
        assert denied.status_code == 403
        first.headers["x-csrf-token"] = csrf
        removed = first.delete(
            path + "/materials/" + changed["materials"][0]["id"] + "?expected_version=2"
        )
        assert removed.status_code == 200
        empty = first.post(
            path + "/recommend", json={"operation_id": str(uuid4()), "expected_version": 3}
        )
        assert empty.status_code == 422, empty.text


def test_timetable_logs_progress_and_plan_isolation(live_server, database_url):
    from itime.learning.journal import progress
    from tests.test_calendar_series import (
        create_account,
        create_term_with_periods,
        fixed_payload,
        recurrence,
    )

    with browser(live_server) as first, browser(live_server) as second:
        create_account(first, database_url)
        create_account(second, database_url)
        term = create_term_with_periods(first)
        base = "/api/v1/learning"
        for day in [2, 4]:
            payload = fixed_payload(
                kind="course",
                name="数据库系统",
                term_id=term["id"],
                start_date=None,
                starts_at=None,
                ends_at=None,
                start_period_number=1,
                end_period_number=2,
                recurrence=recurrence("weekly", weekdays=[day], week_numbers=[1, 2]),
            )
            response = first.post("/api/v1/calendar/series", json=payload)
            assert response.status_code == 201, response.text
        rows = first.get(base + "/timetable").json()["items"]
        ids = [x["id"] for x in rows]
        assert len(ids) == 2
        pick = {"operation_id": str(uuid4()), "groups": [{"series_ids": ids}]}
        assert second.post(base + "/timetable", json=pick).status_code == 409
        r = first.post(base + "/timetable", json=pick)
        assert r.status_code == 200, r.text
        cid = r.json()["ids"][0]
        assert first.post(base + "/timetable", json=pick).json() == r.json()
        path = base + "/courses/" + cid + "/logs"
        for i in [3, 1]:
            entry = {
                "operation_id": str(uuid4()),
                "studied_at": f"2025-02-0{i}T13:00:00+08:00",
                "progress": f"第{i}章",
            }
            assert second.post(path, json=entry).status_code == 404
            r = first.post(path, json=entry)
            assert r.status_code == 200, r.text
            assert first.post(path, json=entry).json() == r.json()
        logs = first.get(base + "/logs").json()["items"]
        assert len(logs) == 2 and progress(logs)["personal"] == "第3章"
        assert second.get(base + "/logs").json()["items"] == []
        assert first.delete(base + "/timetable/" + ids[0] + "?course_id=" + cid).status_code == 200
        assert len(first.get(base + "/courses/" + cid + "/export").json()["logs"]) == 2
        r = first.post(
            base + "/projects",
            json={
                "operation_id": str(uuid4()),
                "goal": "课程论文",
                "course_id": cid,
                "use_ai": False,
            },
        )
        assert r.status_code == 200, r.text
        path = base + "/projects/" + r.json()["id"]
        assert second.get(path).status_code == 404
        plan = first.get(path).json()["plan"]
        plan["status"] = "confirmed"
        assert first.put(path, json={"expected_version": 1, "plan": plan}).status_code == 422
        plan["status"] = "draft"
        assert first.put(path, json={"expected_version": 1, "plan": plan}).status_code == 200
