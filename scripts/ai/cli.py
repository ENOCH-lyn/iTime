#!/usr/bin/env python3
"""iTime AI 控制层统一入口。

用法：
    python scripts/ai/cli.py docs
    python scripts/ai/cli.py links
    python scripts/ai/cli.py files
    python scripts/ai/cli.py verify server|web|android|all
    python scripts/ai/cli.py new-plan --stage M9 --title "..."
    python scripts/ai/cli.py log-entry --id M9-A --title "..."
    python scripts/ai/cli.py plan-index [--write]
    python scripts/ai/cli.py test
"""

import subprocess
import sys
from pathlib import Path

import common

HERE = Path(__file__).resolve().parent

HELP = __doc__


def run_test(argv):
    if argv:
        print("test 不接受参数。")
        return 2
    return subprocess.run(
        [
            sys.executable,
            "-m",
            "unittest",
            "discover",
            "-s",
            str(HERE / "tests"),
            "-v",
        ],
        cwd=str(common.ROOT),
    ).returncode


def main(argv):
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(HELP)
        return 0
    command = argv[0]
    rest = argv[1:]

    if command == "docs":
        import verify

        return verify.main(["docs"] + rest)
    if command in ("files", "links"):
        return subprocess.run(
            [sys.executable, str(HERE / ("check_" + command + ".py"))] + rest,
            cwd=str(common.ROOT),
        ).returncode
    if command == "verify":
        import verify

        return verify.main(rest)
    if command == "new-plan":
        import scaffold

        return scaffold.main_new_plan(rest)
    if command == "log-entry":
        import scaffold

        return scaffold.main_log_entry(rest)
    if command == "plan-index":
        import plan_index

        return plan_index.main(rest)
    if command == "test":
        return run_test(rest)

    print("未知命令：{0}\n".format(command))
    print(HELP)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
