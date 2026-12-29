import json
from datetime import datetime, timedelta
from types import SimpleNamespace
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

import psycopg
import pytest

from itime.ai.agent_runtime import _ensure_proposal, _execute_tool, _turn_messages
from itime.ai.conversation_service import capture_explicit_memory, select_relevant_context
from itime.auth.security import now
from itime.database import Database
from itime.review.memory_service import (
    cleanup_expired_memories,
    memory_context,
    memory_references,
)
from itime.review.personalization import explicit_memories, planning_query
from tests.ai.test_action_proposals import _seed_conversation
from tests.conftest import psycopg_url
from tests.test_calendar_series import create_account
from tests.test_execution_revisions import manual_payload
from tests.test_memories import _seed, lifecycle_payload


def test_memory_instruction_boundaries():
    for text in (
        "不要记住我的作息",
        "你还记住了什么？",
        "今天别安排训练",
        "记住我说过什么？",
        "记住我的密码是示例",
        "记住这一点，但不要保存到记忆",
        "同学说记住吃饭",
        "请记住我习惯早起，但这次不用记录",
    ):
        assert not explicit_memories(text)
    entries = explicit_memories(
        "请帮我记住：我喜欢早上背单词；每周三固定游泳。目标是通过英语考试。帮我排一下。"
    )
    assert [entry.kind for entry in entries] == ["preference", "constraint", "goal"]
    assert "外语" in entries[0].tags and "运动" in entries[1].tags


@pytest.mark.integration
async def test_study_recall_across_conversations_and_invalidation(client, settings, database_url):
    _, user = create_account(client, database_url)
    owner = UUID(user)
    first = _seed_conversation(database_url, owner)
    second = _seed_conversation(database_url, owner)
    database = Database(settings)
    try:
        for conversation in (first, second):
            async with database.transaction() as session:
                await capture_explicit_memory(
                    session,
                    owner,
                    conversation,
                    "记住我喜欢在早上复习微积分；每晚十点后不安排学习。",
                    now(),
                )
        saved = client.get("/api/v1/memories").json()["items"]
        assert len(saved) == 2
        assert all(item["source_conversation_id"] == str(first) for item in saved)
        for number in range(33):
            _seed(client, kind="preference", title="菜谱", content=f"食谱 {number}")
        async with database.transaction() as session:
            initial = await memory_context(
                session, owner, query=planning_query("", [{"title": "高数微积分习题"}])
            )
        assert len(initial) <= 12
        assert "微积分" in initial[0]["content"]
        assert any(row["kind"] == "constraint" for row in initial[:4])
        assert client.get("/api/v1/memories", params={"query": "%"}).json()["items"] == []
        result = client.get("/api/v1/memories", params={"query": "数学", "kind": "preference"})
        assert len(result.json()["items"]) == 1
        assert result.json()["items"][0]["last_used_at"] is None
        entry = initial[0]
        target = f"/api/v1/memories/{entry['id']}"
        edit = client.put(
            target,
            json={
                **lifecycle_payload(1),
                "content": "现在更喜欢在下午复习微积分",
                "title": "复习",
                "kind": "preference",
                "tags": ["数学"],
            },
        )
        assert edit.status_code == 200
        async with database.transaction() as session:
            live = await memory_context(session, owner, references=memory_references(initial))
        assert entry["id"] not in {item["id"] for item in live}
        assert client.request("DELETE", target, json=lifecycle_payload(2)).is_success
        async with database.transaction() as session:
            assert not await select_relevant_context(session, owner, second, "微积分")
        with psycopg.connect(psycopg_url(database_url), autocommit=True) as conn:
            conn.execute(
                "UPDATE memories SET deleted_at=now()-interval '31 days', "
                "purge_after=now()-interval '1 day' WHERE id=%s",
                (entry["id"],),
            )
            await cleanup_expired_memories(database)
            assert conn.execute(
                "SELECT content,tags,source_conversation_id FROM memories WHERE id=%s",
                (entry["id"],),
            ).fetchone() == (None, [], None)
    finally:
        await database.close()


@pytest.mark.integration
async def test_agent_memory_approval_correction_recall_and_pause(client, database_url, settings):
    _, user = create_account(client, database_url)
    owner = UUID(user)
    conversation = _seed_conversation(database_url, owner)
    database = Database(settings)
    deps = SimpleNamespace(
        database=database,
        owner_id=owner,
        conversation_id=conversation,
        run_id=uuid4(),
        response_message_id=None,
    )

    async def propose(name, args, turn):
        return await _ensure_proposal(
            deps,
            {
                "turn": turn,
                "tool_index": 0,
                "messages": [{"role": "user", "content": "我的习惯是午休半小时"}],
            },
            {"name": name, "arguments": args},
            name,
        )

    def apply(proposal, action="apply"):
        return client.post(
            f"/api/v1/ai/tool-proposals/{proposal.id}/{action}",
            json={"operation_id": str(uuid4()), "expected_proposal_version": 1},
        )

    fields = {"kind": "preference", "title": "睡眠", "content": "中午习惯午休半小时"}
    try:
        proposal = await propose("save_memory", fields, 1)
        assert client.get("/api/v1/memories").json()["items"] == []
        assert apply(proposal, "reject").is_success
        assert client.get("/api/v1/memories").json()["items"] == []
        proposal = await propose("save_memory", fields, 2)
        created = apply(proposal)
        assert created.is_success, created.text
        memory = created.json()["memory"]
        assert "作息" in memory["tags"]
        assert apply(proposal).is_success
        assert len(client.get("/api/v1/memories").json()["items"]) == 1
        search = await _execute_tool(
            deps, {}, {"name": "search_memory", "arguments": {"query": "午休"}}
        )
        assert "半小时" not in json.dumps(search, ensure_ascii=False)
        state = {
            "messages": [
                {
                    "role": "tool",
                    "name": "search_memory",
                    "content": json.dumps(search),
                }
            ]
        }
        assert "半小时" in (await _turn_messages(state, deps))[0]["content"]
        target = {"memory_id": str(memory["id"]), "expected_version": 1}
        stale = await propose("trash_memory", target, 3)
        corrected = await propose(
            "update_memory", {**target, **fields, "content": "午休二十分钟"}, 4
        )
        assert corrected.preview["details"]["previous"]["content"] == fields["content"]
        assert apply(corrected).is_success
        assert apply(stale).status_code == 409
        assert json.loads((await _turn_messages(state, deps))[0]["content"])["items"] == []
        current = await propose("trash_memory", {**target, "expected_version": 2}, 5)
        assert apply(current).is_success
        assert client.get("/api/v1/memories").json()["items"] == []
        blocked = await propose("save_memory", fields, 6)
        assert client.put(
            "/api/v1/memory-settings",
            json={
                **lifecycle_payload(1),
                "enabled": False,
            },
        ).is_success
        assert apply(blocked).status_code == 409
        async with database.transaction() as session:
            await capture_explicit_memory(session, owner, conversation, "记住我喜欢跑步", now())
        assert client.get("/api/v1/memories").json()["items"] == []
    finally:
        await database.close()


@pytest.mark.integration
def test_patterns_use_local_days_and_do_not_write(client, database_url):
    create_account(client, database_url)
    day = datetime.now(ZoneInfo("Asia/Shanghai")).date()
    for index in range(1, 6):
        when = day - timedelta(days=index)
        result = client.post(
            "/api/v1/focus-sessions/manual",
            json=manual_payload(
                title="游泳",
                local_started_at=f"{when}T19:00:00",
                local_ended_at=f"{when}T19:30:00",
                effective_duration_seconds=1800,
            ),
        )
        assert result.is_success, result.text
        if index < 5:
            assert client.get("/api/v1/memory-suggestions").json()["items"] == []
    (suggestion,) = client.get("/api/v1/memory-suggestions").json()["items"]
    assert "晚间" in suggestion["content"] and "30 分钟" in suggestion["content"]
    assert "5 天" in suggestion["evidence"] and "运动" in suggestion["tags"]
    assert client.get("/api/v1/memories").json()["items"] == []
    _seed(client, **{k: v for k, v in suggestion.items() if k != "evidence"})
    assert client.get("/api/v1/memory-suggestions").json()["items"] == []
    assert client.put(
        "/api/v1/memory-settings",
        json={
            **lifecycle_payload(1),
            "enabled": False,
        },
    ).is_success
    assert client.get("/api/v1/memory-suggestions").json()["reason"] == "paused"


@pytest.mark.integration
def test_completed_task_patterns_exclude_deleted_and_other_accounts(client, database_url):
    _, owner = create_account(client, database_url, time_zone="Asia/Shanghai")
    with psycopg.connect(psycopg_url(database_url), autocommit=True) as conn:
        day = datetime.now(ZoneInfo("Asia/Shanghai")).date()
        for index in range(1, 6):
            when = day - timedelta(days=index)
            task_id = uuid4()
            conn.execute(
                "INSERT INTO tasks (id,owner_id,title,status,completed_at)"
                " VALUES (%s,%s,'高数作业','completed',%s)",
                (task_id, owner, f"{when}T02:30:00+08:00"),
            )
        (item,) = client.get("/api/v1/memory-suggestions").json()["items"]
        assert "夜间" in item["content"] and "标记完成" in item["evidence"]
        assert "分钟" not in item["content"]
        conn.execute(
            "UPDATE tasks SET deleted_at=now(),purge_after=now()+interval '30 days' WHERE id=%s",
            (task_id,),
        )
        assert client.get("/api/v1/memory-suggestions").json()["items"] == []
        conn.execute("UPDATE tasks SET deleted_at=NULL,purge_after=NULL WHERE id=%s", (task_id,))
    create_account(client, database_url)
    assert client.get("/api/v1/memory-suggestions").json()["items"] == []
