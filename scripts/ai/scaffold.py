"""从模板创建计划、追加日志条目；保证路径与索引同步。"""

import argparse
import datetime
import re
import sys
from pathlib import Path

import common

PLAN_ROW_RE = re.compile(r"^\|\s*\[[^\]]+\]\([^)]+\.md\)")
ID_RE = re.compile(r"^[A-Z]\d+-[A-Z]{1,2}$")
INVALID_FILENAME = re.compile(r'[\\/:*?"<>|]')


def today():
    return datetime.date.today().isoformat()


def normalize_title(title):
    title = title.strip()
    if not title.startswith("iTime"):
        title = "iTime " + title
    if not title.endswith("计划"):
        title = title + "实施计划"
    return title


def default_slug(title):
    slug = title
    if slug.startswith("iTime "):
        slug = slug[len("iTime ") :]
    if slug.endswith("实施计划"):
        slug = slug[: -len("实施计划")]
    slug = INVALID_FILENAME.sub("", slug).strip()
    slug = slug.replace(" ", "")
    return slug or "未命名"


def create_plan(args):
    title = normalize_title(args.title)
    stage = args.stage
    slug = args.slug.strip() if args.slug else default_slug(title)
    filename = "iTime-{0}实施计划.md".format(slug)
    target = common.PLAN_DIR / filename
    readme = common.PLAN_DIR / "README.md"
    template = common.TEMPLATE_DIR / "计划.md"

    if target.exists():
        print("[FAIL] 计划已存在：{0}".format(common.rel(target)))
        return 1
    if not readme.exists():
        print("[FAIL] 缺少计划索引 `doc/计划/README.md`")
        return 1
    if not template.exists():
        print("[FAIL] 缺少模板 `doc/规范/模板/计划.md`")
        return 1

    content = common.read_text(template)
    content = (
        content.replace("{{TITLE}}", title)
        .replace("{{STAGE}}", stage)
        .replace("{{DATE}}", args.date)
    )
    index_text = common.read_text(readme)
    rows = [line for line in index_text.splitlines() if PLAN_ROW_RE.match(line)]
    row = "| [{0}]({1}) | {2} | 未开始 | 待补充 |".format(title, filename, stage)
    if rows:
        last = rows[-1]
        index_text = index_text.replace(last, last + "\n" + row, 1)
    else:
        index_text = index_text.rstrip("\n") + "\n" + row + "\n"

    if args.dry_run:
        print("[DRY-RUN] 创建 {0}".format(common.rel(target)))
        print("[DRY-RUN] 登记索引 {0}".format(common.rel(readme)))
        return 0

    with target.open("w", encoding="utf-8", newline="\n") as stream:
        stream.write(content)
    with readme.open("w", encoding="utf-8", newline="\n") as stream:
        stream.write(index_text)
    print("已创建 {0}".format(common.rel(target)))
    print("已登记 {0}".format(common.rel(readme)))
    print("下一步：填写背景与任务，完成后把状态改为已完成并补日志锚点。")
    return 0


def append_log(args):
    if not ID_RE.match(args.id):
        print("[FAIL] 日志编号应形如 M9-A 或 M7-AB")
        return 1
    log_name = args.log
    log_path = common.LOG_DIR / log_name
    template = common.TEMPLATE_DIR / "日志条目.md"
    if not log_path.exists():
        print("[FAIL] 日志文件不存在：{0}".format(common.rel(log_path)))
        return 1
    if not template.exists():
        print("[FAIL] 缺少模板 `doc/规范/模板/日志条目.md`")
        return 1

    heading = "## {0}：{1}".format(args.id, args.title.strip())
    current = common.read_text(log_path)
    if heading in current:
        print("[FAIL] 日志条目已存在：{0}".format(heading))
        return 1

    body = ""
    if args.body_file:
        body = common.read_text(Path(args.body_file)).strip()
    elif args.body:
        body = args.body.strip()

    content = common.read_text(template)
    content = (
        content.replace("{{ID}}", args.id)
        .replace("{{TITLE}}", args.title.strip())
        .replace("{{DATE}}", args.date)
    )
    if body:
        content = content.replace(
            "- （只写已经发生的事实。）", "\n".join("- " + line if line else "-" for line in body.splitlines())
        )
    if not content.endswith("\n"):
        content += "\n"

    anchor = common.slugify("{0}：{1}".format(args.id, args.title.strip()))
    if args.dry_run:
        print("[DRY-RUN] 追加到 {0}".format(common.rel(log_path)))
        print("[DRY-RUN] 锚点 #{0}".format(anchor))
        return 0

    with log_path.open("a", encoding="utf-8", newline="\n") as stream:
        if not current.endswith("\n"):
            stream.write("\n")
        stream.write("\n" + content)
    print("已追加 {0}".format(heading))
    print("锚点：#{0}".format(anchor))
    print("请把计划中的证据链接指向该锚点，并运行 `python scripts/ai/cli.py docs`。")
    return 0


def main_new_plan(argv=None):
    parser = argparse.ArgumentParser(description="按模板创建计划并登记索引")
    parser.add_argument("--stage", required=True, help="阶段，如 M9")
    parser.add_argument("--title", required=True, help="计划标题，如 'Android 离线同步'")
    parser.add_argument("--slug", help="文件名中的主题，默认从标题生成")
    parser.add_argument("--date", default=today(), help="更新日期，默认今天")
    parser.add_argument("--dry-run", action="store_true")
    return create_plan(parser.parse_args(argv if argv is not None else sys.argv[1:]))


def main_log_entry(argv=None):
    parser = argparse.ArgumentParser(description="按模板追加验收日志")
    parser.add_argument("--id", required=True, help="日志编号，如 M9-A")
    parser.add_argument("--title", required=True, help="日志标题")
    parser.add_argument("--body", help="实际完成内容，多行用分号或换行")
    parser.add_argument("--body-file", help="从文件读取实际完成内容")
    parser.add_argument("--log", default="iTime-Web实施与验证.md", help="日志文件名")
    parser.add_argument("--date", default=today(), help="日期，默认今天")
    parser.add_argument("--dry-run", action="store_true")
    return append_log(parser.parse_args(argv if argv is not None else sys.argv[1:]))
