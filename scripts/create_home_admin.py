"""Interactive administrator setup for the paired local installation."""

import argparse
import asyncio
import json
import os
import subprocess
import sys
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / ".local" / "itime-home"


def configure() -> None:
    config = json.loads((RUNTIME / "settings.json").read_text(encoding="utf-8"))
    for name in (
        "ENCRYPTION_KEY", "AI_ENCRYPTION_KEY",
        "CALENDAR_SUBSCRIPTION_ENCRYPTION_KEY", "EXPORT_ENCRYPTION_KEY",
    ):
        os.environ["ITIME_" + name] = config[name]
    os.environ.update(
        ITIME_ENVIRONMENT="development",
        ITIME_PUBLIC_ORIGIN="http://127.0.0.1:18765",
        ITIME_DATABASE_URL=(
            "postgresql+psycopg://itime:" + config["password"]
            + "@127.0.0.1:18767/postgres"
        ),
    )
    os.chdir(ROOT / "server")
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())


async def check_connection() -> None:
    from itime.config import get_settings
    from itime.database import Database
    from sqlalchemy import text

    database = Database(get_settings())
    try:
        async with database.transaction() as session:
            await session.execute(text("SELECT 1"))
    finally:
        await database.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="创建 iTime 本机版管理员")
    parser.add_argument("--check", action="store_true", help="只检查配置与连接，不创建账号")
    args = parser.parse_args()
    try:
        configure()
        if args.check:
            asyncio.run(check_connection())
            print("本机配置与数据库连接正常。未创建或修改账号。")
            return 0

        print("iTime 本机版 · 创建管理员")
        print("请使用尚未注册的邮箱。管理员密码至少 12 位，输入时不显示字符。")
        email = input("管理员邮箱（直接回车取消）：").strip()
        if not email:
            print("已取消。未创建账号。")
            return 0

        from itime.admin.operations import AdminOperationError, normalize_email

        try:
            email = normalize_email(email)
        except AdminOperationError as error:
            print(str(error))
            return 1

        from home_keys import local_address
        from itime_home import ready

        if not ready():
            print("正在启动本机服务，请稍候…", flush=True)
            subprocess.run(
                [sys.executable, "-X", "utf8", str(ROOT / "scripts/itime_home.py"), "silent"],
                cwd=ROOT, check=True,
            )
        os.environ["ITIME_ALLOWED_HOSTS"] = json.dumps(
            ["localhost", "127.0.0.1", "10.0.2.2", local_address()]
        )
        from itime.admin.cli import execute

        try:
            link = asyncio.run(execute(argparse.Namespace(
                command="create", email=email, password_stdin=False,
            )))
        except AdminOperationError as error:
            print(str(error))
            print("如果邮箱已存在，请重新运行并使用其他邮箱。")
            return 1

        print("管理员已创建。请在浏览器中完成身份验证器设置，并保存恢复码。")
        print("设置链接有效期为 30 分钟，请勿转发给他人。")
        print(link)
        if not webbrowser.open(link):
            print("浏览器未自动打开，请复制上面的完整链接打开。")
        return 0
    except (KeyboardInterrupt, EOFError):
        print("\n操作已取消。")
        return 1
    except Exception:  # noqa: BLE001 -- Bootstrap failures must not expose database credentials.
        print("未能完成操作。请确认项目目录完整，双击“启动 iTime.cmd”后重试。")
        print("如果已提交过账号信息，可先到本机后台尝试登录，避免重复创建。")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
