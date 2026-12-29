"""Windows launcher for the paired iTime desktop and Android installation."""

import asyncio
import json
import os
import secrets
import subprocess
import sys
import time
import urllib.request
import webbrowser
from pathlib import Path

from cryptography.fernet import Fernet

from home_keys import BASE, certificate, local_address

ROOT = BASE.parents[1]
WEB = "http://127.0.0.1:18765"
PG = BASE / "pg/bin"
DATA = BASE / "data"
STOP = BASE / "stop"
PHONE = ROOT / "output/手机连接地址.txt"
CREATE = subprocess.CREATE_NO_WINDOW
os.chdir(ROOT / "server")
sys.stdout.reconfigure(encoding="utf-8")
asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())


def dbtool(tool, *options, check=True):
    return subprocess.run(
        [PG / (tool + ".exe"), "-D", DATA, *options], check=check,
        creationflags=CREATE, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT,
    ).returncode


def database(ip):
    settings = BASE / "settings.json"
    if not settings.exists():
        if (DATA / "PG_VERSION").exists():
            raise RuntimeError("Missing local configuration")
        config = {name: Fernet.generate_key().decode() for name in (
            "ENCRYPTION_KEY", "AI_ENCRYPTION_KEY", "CALENDAR_SUBSCRIPTION_ENCRYPTION_KEY",
            "EXPORT_ENCRYPTION_KEY",
        )}
        config["password"] = secrets.token_urlsafe(36)
        settings.write_text(json.dumps(config), encoding="ascii")
    cfg = json.loads(settings.read_text(encoding="ascii"))
    password = cfg.pop("password")
    cfg.pop("PXPLORE_ROOT", None)  # Legacy local installs used an external kernel.
    if not (DATA / "PG_VERSION").exists():
        temp = BASE / "init-password"
        try:
            temp.write_text(password, encoding="ascii")
            dbtool("initdb", "-U", "itime", "--encoding=UTF8", "--locale=C",
                   "--auth=scram-sha-256", "--pwfile", temp)
        finally:
            temp.unlink(missing_ok=True)
    if dbtool("pg_ctl", "status", check=False):
        dbtool("pg_ctl", "-l", BASE / "pg.log", "-o",
               "-p 18767 -h 127.0.0.1 -c max_connections=60", "-w", "start")
    cfg.update({
        "DATABASE_URL": f"postgresql+psycopg://itime:{password}@127.0.0.1:18767/postgres",
        "ALLOWED_HOSTS": json.dumps(["localhost", "127.0.0.1", "10.0.2.2", ip]),
        "PUBLIC_ORIGIN": WEB, "ENVIRONMENT": "development", "LOCAL_MEMORY_CHAT": "true",
    })
    os.environ.update({"ITIME_" + key: value for key, value in cfg.items()})
    from alembic import command
    from alembic.config import Config
    command.upgrade(Config(str(ROOT / "server/alembic.ini")), "head")


def runtime_status():
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(
            WEB + "/home-status", timeout=1
        ) as result:
            return json.load(result)
    except (OSError, ValueError):
        return None


def ready():
    status = runtime_status()
    return status.get("itime_home") if status else None


async def serve(ip):
    import uvicorn
    from starlette.responses import FileResponse, JSONResponse
    from starlette.staticfiles import StaticFiles
    from itime.main import create_app
    from itime.ai.worker import run as run_ai_worker
    from itime.review.memory_service import cleanup_expired_memories

    app = create_app()
    worker = asyncio.create_task(run_ai_worker(), name="itime-ai-worker")
    dist = BASE / "web"
    app.mount("/assets", StaticFiles(directory=dist / "assets"))

    @app.get("/home-status", include_in_schema=False)
    async def status():
        return JSONResponse({"itime_home": ip, "ai_worker": not worker.done()})

    @app.get("/{path:path}", include_in_schema=False)
    async def index(path: str):
        if path.startswith("api/"):
            return JSONResponse({"error": {"message": "未找到接口。"}}, status_code=404)
        filename = path if path == "pcm-recorder-worklet.js" else "index.html"
        return FileResponse(dist / filename, headers={"Cache-Control": "no-cache"})

    async def phone(scope, receive, send):
        if scope["type"] == "http":
            path = scope["path"]
            if not (path.startswith("/api/v1/") or path in ("/api/ready", "/api/health")) or (
                path.startswith("/api/v1/admin")
            ):
                await JSONResponse({"detail": "Not found"}, status_code=404)(scope, receive, send)
                return
        await app(scope, receive, send)

    common = dict(access_log=False, log_level="warning", lifespan="off", proxy_headers=False)
    if os.name == "nt":
        common["loop"] = "asyncio:SelectorEventLoop"
    configs = [uvicorn.Config(app, host="127.0.0.1", port=18765, **common)]
    for host in sorted({"127.0.0.1", ip}):
        configs.append(uvicorn.Config(phone, host=host, port=18766, **common,
                       ssl_certfile=str(BASE / "server.pem"), ssl_keyfile=str(BASE / "server.key")))
    servers = [uvicorn.Server(c) for c in configs]
    tasks = [asyncio.create_task(s.serve()) for s in servers]
    try:
        last_cleanup = 0
        while not STOP.exists() and not worker.done() and not any(task.done() for task in tasks):
            if time.monotonic() - last_cleanup > 60:
                await cleanup_expired_memories(app.state.database)
                last_cleanup = time.monotonic()
            await asyncio.sleep(0.5)
    finally:
        for server in servers:
            server.should_exit = True
        worker.cancel()
        await asyncio.gather(worker, return_exceptions=True)
        await asyncio.gather(*tasks, return_exceptions=True)
        await app.state.database.close()


def main():
    action = sys.argv[1] if len(sys.argv) > 1 else "start"
    if action == "serve":
        import msvcrt
        with (BASE / "run.lock").open("a+b") as lock:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            STOP.unlink(missing_ok=True)
            ip = local_address()
            certificate(ip)
            try:
                database(ip)
                PHONE.write_text(
                    f"电脑网页  {WEB}/login\n手机服务器地址  https://{ip}:18766/\n"
                    "手机与电脑连接同一个 Wi-Fi。更换网络后请重新启动 iTime。\n",
                    encoding="utf-8-sig",
                )
                asyncio.run(serve(ip))
            finally:
                if (DATA / "PG_VERSION").exists():
                    dbtool("pg_ctl", "-m", "fast", "-w", "stop", check=False)
                STOP.unlink(missing_ok=True)
        return
    if action == "stop":
        STOP.touch()
        for _ in range(90):
            if not (DATA / "postmaster.pid").exists() and not ready():
                print("iTime 已停止。")
                return
            time.sleep(0.5)
        raise SystemExit("停止超时，请检查运行日志。")
    status = runtime_status()
    ip = status.get("itime_home") if status else None
    if ip and (ip != local_address() or not status.get("ai_worker")):
        print("正在重启本机服务以启用 AI 工作进程…", flush=True)
        STOP.touch()
        for _ in range(60):
            if not (DATA / "postmaster.pid").exists() and not ready():
                break
            time.sleep(0.5)
        ip = ready()
        if ip:
            raise SystemExit("旧服务尚未停止，请稍后再试。")
    if not ip:
        print("正在启动 iTime，请稍候…", flush=True)
        with (BASE / "home.log").open("ab") as log:
            process = subprocess.Popen(
                [sys.executable, str(Path(__file__).resolve()), "serve"], stdin=subprocess.DEVNULL,
                creationflags=CREATE, stdout=log, stderr=log,
            )
            for _ in range(180):
                ip = ready()
                if ip or process.poll() is not None:
                    break
                time.sleep(0.5)
        if not ip:
            raise SystemExit("启动失败，请查看 .local\\itime-home\\home.log。")
    status = runtime_status()
    if not status or not status.get("ai_worker"):
        raise SystemExit("AI 工作进程未就绪，请查看 .local\\itime-home\\home.log。")
    print("AI 工作进程已启动，关闭此窗口不影响后台运行。")
    print(f"电脑网页  {WEB}/login\n手机服务器地址  https://{ip}:18766/")
    if action == "start":
        webbrowser.open(WEB + "/login")


if __name__ == "__main__":
    main()
