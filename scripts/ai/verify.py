"""统一验证入口：把计划与日志里重复的命令收敛为可执行步骤。"""

import argparse
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import check_docs
import check_files
import check_links
import common


def executable(name):
    found = shutil.which(name)
    if found:
        return found
    if os.name == "nt" and not name.lower().endswith(".exe"):
        found = shutil.which(name + ".exe")
    return found


def gradlew():
    if os.name == "nt":
        path = common.ROOT / "android" / "gradlew.bat"
    else:
        path = common.ROOT / "android" / "gradlew"
    return path if path.exists() else None


def command_available(command):
    if Path(command[0]).is_absolute():
        return Path(command[0]).is_file()
    if Path(command[0]).name in ("gradlew", "gradlew.bat"):
        return gradlew() is not None
    return executable(command[0]) is not None


def build_steps(target, e2e=False):
    steps = []
    if target in ("docs", "all"):
        steps.extend(
            [
                ("文件规范（F-*）", "doc", check_files),
                ("计划与日志（DOC-*）", "doc", check_docs),
                ("链接与锚点（DOC-05）", "doc", check_links),
            ]
        )
    if target in ("server", "all"):
        steps.extend(
            [
                ("服务端 Ruff", ["uv", "run", "ruff", "check", "."], "server"),
                ("服务端 pytest", ["uv", "run", "pytest", "-q"], "server"),
                ("迁移一致性", ["uv", "run", "alembic", "check"], "server"),
                ("服务端构建", ["uv", "build", "--no-sources"], "server"),
            ]
        )
    if target in ("web", "all"):
        steps.append(("Web 构建", ["pnpm", "build"], "web"))
        if e2e:
            steps.append(("Web Playwright", ["pnpm", "test:e2e"], "web"))
    if target == "android":
        steps.append(
            (
                "Android JVM 单测",
                [str(gradlew() or "gradlew"), ":app:testDebugUnitTest"],
                "android",
            )
        )
    return steps


def run_doc_step(label, module):
    print("\n==> {0}".format(label))
    return module.main([])


def run_command(label, command, cwd_name, dry_run=False):
    cwd = common.ROOT / cwd_name
    printable = " ".join(command)
    if dry_run:
        print("[DRY-RUN] ({0}) {1}  # {2}".format(cwd_name, printable, label))
        return 0
    if not command_available(command):
        print(
            "[FAIL] 缺少可执行命令 `{0}`，无法执行「{1}」。".format(
                command[0], label
            )
        )
        return 127
    print("\n==> {0}\n    ({1}) {2}".format(label, cwd_name, printable))
    started = time.time()
    command = list(command)
    command[0] = executable(command[0]) or command[0]
    if os.name != "nt" and Path(command[0]).name == "gradlew":
        command = ["sh"] + command
    try:
        result = subprocess.run(command, cwd=str(cwd))
    except OSError as exc:
        print("[FAIL] {0} 无法启动：{1}".format(label, exc))
        return 127
    elapsed = time.time() - started
    if result.returncode == 0:
        print("[PASS] {0}（{1:.1f}s）".format(label, elapsed))
    else:
        print(
            "[FAIL] {0} 退出码 {1}（{2:.1f}s）".format(
                label, result.returncode, elapsed
            )
        )
    return result.returncode


def check_prerequisites(steps, dry_run):
    missing = []
    for step in steps:
        if len(step) == 3 and isinstance(step[1], str):
            continue
        command = step[1]
        if not command_available(command):
            missing.append(command[0])
    if missing and not dry_run:
        print(
            "提示：缺少 {0}；对应步骤会失败，请先按 README 安装依赖。".format(
                "、".join(sorted(set(missing)))
            )
        )
    if not (common.ROOT / ".env.local").exists() and any(
        step[2] == "server" for step in steps if len(step) == 3
    ):
        print("提示：缺少 `.env.local`；服务端测试前先运行 `python scripts/bootstrap.py`。")


def main(argv=None):
    parser = argparse.ArgumentParser(description="运行文档门禁与项目验证")
    parser.add_argument(
        "target",
        nargs="?",
        default="docs",
        choices=["docs", "files", "links", "server", "web", "android", "all"],
        help="验证目标，默认 docs",
    )
    parser.add_argument("--e2e", action="store_true", help="Web 目标追加 Playwright")
    parser.add_argument(
        "--dry-run", action="store_true", help="只打印将要执行的命令，不实际运行"
    )
    parser.add_argument(
        "--keep-going", action="store_true", help="某一步失败后继续执行后续步骤"
    )
    args = parser.parse_args(argv if argv is not None else sys.argv[1:])

    if args.target == "files":
        if args.dry_run:
            print("[DRY-RUN] 文件检查；仅预览，未执行验证。")
            return 0
        return check_files.main([])
    if args.target == "links":
        if args.dry_run:
            print("[DRY-RUN] 链接检查；仅预览，未执行验证。")
            return 0
        return check_links.main([])

    steps = build_steps(args.target, args.e2e)
    if not steps:
        print("没有可执行的步骤。")
        return 2
    check_prerequisites(steps, args.dry_run)

    failures = []
    for step in steps:
        if len(step) == 3 and isinstance(step[1], str):
            label, _kind, module = step
            if args.dry_run:
                print("[DRY-RUN] 文档检查：{0}".format(label))
                continue
            code = run_doc_step(label, module)
        else:
            label, command, cwd_name = step
            code = run_command(label, command, cwd_name, args.dry_run)
        if code != 0:
            failures.append(label)
            if not args.keep_going:
                break

    print("\n== 验证汇总 ==")
    if failures:
        print("失败：{0}".format("、".join(failures)))
        return 1
    print("仅预览，未执行验证。" if args.dry_run else "全部通过。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
