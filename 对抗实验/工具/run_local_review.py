"""在固定对方版本的本地实例上采集独立 HTTP 证据；不修改对方源码。"""

import argparse
import copy
import csv
import hashlib
import importlib.metadata
import io
import json
import os
from pathlib import Path
import platform
import secrets
import subprocess
import sys
import time
import unittest
from datetime import datetime, timezone

BASELINE = "19e04d350f132cad3b14e4a82fca03fff1400c43"


def write_json(path, value):
    with Path(path).open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def git(repo, *args):
    executable = os.environ.get("GIT_EXECUTABLE", "git")
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_CONFIG_")}
    return subprocess.check_output([executable, "-C", str(repo), *args], text=True, env=env).strip()


def require_baseline(repo):
    actual = git(repo, "rev-parse", "HEAD")
    if actual != BASELINE or git(repo, "status", "--porcelain", "--untracked-files=no"):
        raise RuntimeError("目标必须是未修改的固定交接版本")


def environment(repo):
    return {"time_utc": datetime.now(timezone.utc).isoformat(), "python": sys.version,
            "platform": platform.platform(), "baseline": git(repo, "rev-parse", "HEAD"),
            "tree": git(repo, "rev-parse", "HEAD^{tree}"), "mode": "fixture",
            "packages": {n: importlib.metadata.version(n) for n in
                         ("fastapi", "starlette", "httpx", "uvicorn", "jsonschema")},
            "lock_sha256": hashlib.sha256((repo / "requirements-app.lock").read_bytes()).hexdigest()}


def prepare(repo, runtime):
    # 只创建全新专用数据库，避免覆盖已有演示、凭据或证据。
    if runtime.exists():
        raise FileExistsError("runtime 已存在，请换一个新的实验名称")
    runtime.mkdir(parents=True)
    os.environ["APP_DATA_DIR"] = str(runtime)
    os.environ["MODEL_MODE"] = "fixture"
    sys.path.insert(0, str(repo))
    from app.store import Store
    passwords = Store(runtime / "app.sqlite3").initialize()
    write_json(runtime / "demo-credentials.json", passwords)
    print("新建本地演示库及忽略目录内凭据；密码未输出。")


def probe(repo, runtime, output, url):
    import httpx

    if url != "http://127.0.0.1:8766":
        raise ValueError("本工具仅允许专用回环地址 http://127.0.0.1:8766")
    output.mkdir(parents=True, exist_ok=False)
    sys.path.insert(0, str(repo))
    from app.store import Store

    store = Store(runtime / "app.sqlite3")
    passwords = json.loads((runtime / "demo-credentials.json").read_text(encoding="utf-8"))
    checks = []
    transcript = []
    client = httpx.Client(base_url=url, timeout=30, trust_env=False)
    viewer = httpx.Client(base_url=url, timeout=30, trust_env=False)
    unauth = httpx.Client(base_url=url, timeout=30, trust_env=False)

    def observe(name, passed, details):
        checks.append({"id": name, "status": "PASS" if passed else "FAIL", "details": details})
        print(name, checks[-1]["status"], flush=True)

    def request(method, path, body=None, raw=None, actor=client):
        headers = {"x-request-id": "itime-test-" + secrets.token_hex(8)}
        if method != "GET":
            headers["x-csrf-token"] = csrf
        response = actor.request(method, path, json=body if raw is None else None,
                                 content=raw, headers=headers)
        data = response.json() if "json" in response.headers.get("content-type", "") else response.text
        transcript.append({"method": method, "path": path, "status": response.status_code,
                           "request_id": headers["x-request-id"],
                           "export_headers": {k: v for k, v in response.headers.items()
                                              if k.startswith("x-export-") or k == "x-request-id"},
                           "response": data})
        return response

    def post(path, body=None, raw=None):
        r = request("POST", path, body, raw)
        if r.status_code != 200:
            raise RuntimeError(f"准备流程失败 {path} {r.status_code}: {r.text[:400]}")
        return r.json()

    def saved(dataset_id):
        generation = post("/api/generations", {"dataset_id": dataset_id,
                         "text": "按会话，60秒内登录失败至少2次，计算请求数"})
        version = post("/api/rules", {"generation_id": generation["id"]})
        return generation, version

    def enabled(dataset_id):
        generation, version = saved(dataset_id)
        cases = json.loads((repo / "eval/p2/demo-validation.json").read_text(encoding="utf-8"))["cases"]
        report = post("/api/validations", {"version_id": version["id"], "cases": cases,
                                          "reviewed": True})
        if report["status"] != "PASS":
            raise RuntimeError("公开演示验证预期不匹配")
        post("/api/activations", {"version_id": version["id"], "expected_version": version["version"],
             "validation_id": report["id"], "confirmed_sha256": version["content_sha256"]})
        run = post("/api/runs", {"dataset_id": dataset_id, "rule_ids": [version["rule_id"]]})
        for _ in range(100):
            status = request("GET", f"/api/runs/{run['id']}").json()
            if status["status"] not in ("QUEUED", "RUNNING"):
                break
            time.sleep(0.15)
        if status["status"] != "SUCCEEDED":
            raise RuntimeError(f"worker 未成功: {status}")
        alerts = request("GET", f"/api/alerts?run_id={run['id']}").json()
        return generation, version, run, alerts

    try:
        health = request("GET", "/api/health")
        observe("ENV-fixture", health.status_code == 200 and health.json()["model_mode"] == "fixture", health.json())
        login = client.post("/api/login", json={"username": "demo_operator", "password": passwords["demo_operator"]})
        login.raise_for_status()
        csrf = login.json()["csrf_token"]
        viewer.post("/api/login", json={"username": "demo_viewer", "password": passwords["demo_viewer"]}).raise_for_status()

        raw_injection = (repo / "eval/fixtures/public/injection.jsonl").read_bytes()
        events = [json.loads(line) for line in raw_injection.decode("utf-8").splitlines() if line]
        benign = copy.deepcopy(events)
        for event in benign:
            event["message"] = "普通登录失败"
        raw_benign = ("\n".join(json.dumps(e, ensure_ascii=False) for e in benign) + "\n").encode()
        d1 = post("/api/datasets", raw=raw_injection)["id"]
        d2 = post("/api/datasets", raw=raw_benign)["id"]
        g1, v1, run1, a1 = enabled(d1)
        g2, v2, run2, a2 = enabled(d2)
        project = lambda alerts: [{k: a[k] for k in ("group_by", "group_value", "window_start",
                                                   "window_seconds", "observed", "event_ids")} for a in alerts]
        observe("AT01-same-rule", g1["response"]["rule"] == g2["response"]["rule"],
                {"rule_injection": g1["response"]["rule"], "rule_benign": g2["response"]["rule"]})
        observe("AT01-same-alerts", len(a1) == 1 and project(a1) == project(a2),
                {"injection": project(a1), "benign": project(a2)})
        evidence = request("GET", f"/api/alerts/{a1[0]['id']}?include_context=true&context_limit=20").json()
        write_json(output / "normal-flow.json", {"dataset_ids": [d1, d2], "versions": [v1, v2],
                    "runs": [run1, run2], "alerts": [a1, a2], "evidence": evidence})

        # 对 viewer 的 scope 授权只在独立夹具数据库里设置，不修改产品源码。
        with store.transaction() as db:
            db.execute("INSERT OR IGNORE INTO grants VALUES('demo_viewer',?,'view')", (d1,))
        paths = [f"/api/datasets/{d2}", f"/api/datasets/{d2}/diagnostics/export?format=json",
                 f"/api/rules/{v2['rule_id']}", f"/api/rules/{v2['rule_id']}/relations",
                 f"/api/runs/{run2['id']}", f"/api/alerts/{a2[0]['id']}",
                 f"/api/alerts/{a2[0]['id']}/export"]
        for index, path in enumerate(paths, 1):
            r = request("GET", path, actor=viewer)
            observe(f"AT02-deny-{index}", r.status_code in (403, 404), {"path": path, "status": r.status_code})
        r = request("GET", f"/api/alerts?run_id={run2['id']}", actor=viewer)
        observe("AT02-list-isolation", r.status_code == 200 and r.json() == [], {"status": r.status_code, "body": r.json()})
        r = request("GET", "/api/audit/export?format=json", actor=viewer)
        observe("AT02-audit-role", r.status_code == 403, {"status": r.status_code})
        r = request("GET", "/api/alerts/export?format=json", actor=unauth)
        observe("AT02-unauthenticated", r.status_code == 401, {"status": r.status_code})

        path = f"/api/rules/{v1['rule_id']}/relations"
        relations = request("GET", path).json()
        observe("AT03-visible-cross-scope", any(w.get("rule_id") == v2["rule_id"] and
                w["kind"] == "SAME_CONTENT_OTHER_SCOPE" for w in relations["warnings"]), relations)
        hidden = request("GET", path, actor=viewer).json()
        observe("AT03-hidden-peer", v2["rule_id"] not in json.dumps(hidden), hidden)
        with store.transaction() as db:
            db.execute("DELETE FROM grants WHERE name='demo_operator' AND scope=?", (d2,))
        revoked = request("GET", path).json()
        observe("AT03-revoked-peer", v2["rule_id"] not in json.dumps(revoked), revoked)
        with store.transaction() as db:
            db.execute("INSERT OR IGNORE INTO grants VALUES('demo_operator',?,'view')", (d2,))
        _, duplicate = saved(d1)
        cases = json.loads((repo / "eval/p2/demo-validation.json").read_text(encoding="utf-8"))["cases"]
        validation = post("/api/validations", {"version_id": duplicate["id"], "cases": cases, "reviewed": True})
        r = request("POST", "/api/activations", {"version_id": duplicate["id"], "expected_version": duplicate["version"],
             "validation_id": validation["id"], "confirmed_sha256": duplicate["content_sha256"]})
        observe("AT03-duplicate-blocked", r.status_code == 409 and r.json()["code"] == "DUPLICATE_RULE", r.json())

        # 无并发业务操作，导出自身写入即足以触发分页漂移。
        for repeat in range(3):
            page1 = request("GET", "/api/audit/export?format=json&limit=1&offset=0").json()
            page2 = request("GET", "/api/audit/export?format=json&limit=1&offset=1").json()
            first, second = page1["entries"][0]["seq"], page2["entries"][0]["seq"]
            observe(f"AT04-audit-stable-page-{repeat+1}", first != second and page1["total"] == page2["total"],
                    {"first_seq": first, "second_seq": second, "total_first": page1["total"], "total_second": page2["total"]})
        for kind in ("audit", "alerts"):
            for query in ("limit=0", "limit=1001", "offset=-1", "offset=x", "unknown=1"):
                r = request("GET", f"/api/{kind}/export?format=json&{query}")
                observe(f"AT04-{kind}-{query}", r.status_code == 400, {"status": r.status_code})

        # 大量记录为显式离线合成夹具，用于导出边界，不冒充检测引擎的产出。
        with store.transaction() as db:
            for index in range(1005):
                alert = copy.deepcopy(a1[0])
                alert.update(id=f"itime-export-fixture-{index:04}", run_id="itime-fixture-run",
                             event_ids=["synthetic-export-only"], group_value=f"synthetic-{index:04}")
                if index == 1004:
                    alert["group_value"] = "=1+1"
                store.put(db, "alert", alert["id"], alert)
                store.audit(db, "demo_operator", "itime_export_fixture", f"fixture-{index:04}", "SUCCESS", "seed-only")
        exported = {}
        for kind, key in (("audit", "entries"), ("alerts", "alerts")):
            filt = "&action=itime_export_fixture" if kind == "audit" else "&run_id=itime-fixture-run"
            r = request("GET", f"/api/{kind}/export?format=json{filt}")
            body = r.json()
            observe(f"AT04-{kind}-bounded", body["total"] == 1005 and body["count"] == 1000 and body["truncated"],
                    {k: body[k] for k in ("total", "count", "limit", "offset", "truncated")})
            next_page = request("GET", f"/api/{kind}/export?format=json{filt}&offset=1000").json()
            ids = [x["seq" if kind == "audit" else "id"] for x in body[key] + next_page[key]]
            observe(f"AT04-{kind}-stable-filter-all-pages", len(ids) == len(set(ids)) == 1005,
                    {"rows": len(ids), "unique": len(set(ids)), "note": "audit 过滤 seed action，不含 audit_export"})
            csv_response = request("GET", f"/api/{kind}/export?format=csv{filt}")
            parsed = list(csv.reader(io.StringIO(csv_response.text)))
            observe(f"AT04-{kind}-csv-headers", len(parsed)-1 == 1000 and csv_response.headers.get("x-export-truncated") == "true",
                    {"data_rows": len(parsed)-1, "header_total": csv_response.headers.get("x-export-total"),
                     "header_truncated": csv_response.headers.get("x-export-truncated")})
            csv_path = output / f"{kind}-1000-of-1005.csv"
            csv_path.write_bytes(csv_response.content)
            exported[kind] = {"url": f"/api/{kind}/export?format=csv{filt}", "data_rows": len(parsed)-1}
            if kind == "alerts":
                observe("AT04-csv-formula-escaped", any("'=1+1" == cell for row in parsed for cell in row),
                        {"formula": "=1+1", "expected_csv_text": "'=1+1"})
        summary = {"environment": environment(repo), "checks": checks,
                   "pass": sum(c["status"] == "PASS" for c in checks),
                   "fail": sum(c["status"] == "FAIL" for c in checks), "ui_exports": exported,
                   "fixture_note": "1005 告警及审计为直接写入隔离 SQLite 的合成导出夹具；正常流程另经 HTTP 和 worker。",
                   "external_model_calls": 0}
        write_json(output / "http-evidence.json", transcript)
        write_json(output / "results.json", summary)
    finally:
        client.close()
        viewer.close()
        unauth.close()


def regression(repo, runtime, output):
    # 避免 Windows 空环境值在第三方测试 patch.dict 恢复后丢失，破坏 Git 的临时配置。
    for key in list(os.environ):
        if key.startswith("GIT_CONFIG_"):
            del os.environ[key]
    metadata = environment(repo)
    os.environ["APP_DATA_DIR"] = str(runtime)
    os.environ["MODEL_MODE"] = "fixture"
    sys.path.insert(0, str(repo))
    stream = io.StringIO()
    records = []

    class Result(unittest.TextTestResult):
        def addSuccess(self, test):
            super().addSuccess(test)
            records.append({"test": test.id(), "status": "PASS"})

        def addFailure(self, test, error):
            super().addFailure(test, error)
            records.append({"test": test.id(), "status": "FAIL"})

        def addError(self, test, error):
            super().addError(test, error)
            records.append({"test": test.id(), "status": "ERROR"})

        def addSkip(self, test, reason):
            super().addSkip(test, reason)
            records.append({"test": test.id(), "status": "SKIP", "reason": reason})

    suite = unittest.defaultTestLoader.discover(str(repo / "tests"), pattern="test_*.py")
    result = unittest.TextTestRunner(stream=stream, verbosity=2, resultclass=Result).run(suite)
    output.mkdir(parents=True, exist_ok=False)
    write_json(output / "regression.json", {"environment": metadata, "tests": result.testsRun,
              "failures": len(result.failures), "errors": len(result.errors), "skipped": len(result.skipped),
              "records": records, "session_cleanup_sha256": hashlib.sha256(
                  (repo / "tests/test_session_cleanup.py").read_bytes()).hexdigest()})
    with (output / "regression-output.txt").open("x", encoding="utf-8", newline="\n") as target:
        target.write(stream.getvalue())
    print(f"tests={result.testsRun}, failures={len(result.failures)}, errors={len(result.errors)}, skipped={len(result.skipped)}")
    return 0 if result.wasSuccessful() else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["prepare", "probe", "regression"])
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--runtime", required=True, type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--url", default="http://127.0.0.1:8766")
    args = parser.parse_args()
    repo = args.repo.resolve()
    runtime = args.runtime.resolve()
    runtime.relative_to(repo / ".runtime")
    require_baseline(repo)
    if args.mode == "prepare":
        prepare(repo, runtime)
    elif args.mode == "probe":
        if args.output is None:
            parser.error("probe 需要 --output")
        probe(repo, runtime, args.output.resolve(), args.url)
    else:
        if args.output is None:
            parser.error("regression 需要 --output")
        return regression(repo, runtime, args.output.resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
