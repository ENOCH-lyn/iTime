"""从模板创建计划、追加日志条目；保证路径与索引同步。"""

import argparse
import datetime
import re
import sys
from pathlib import Path

import common
import plan_index

PLAN_ROW_RE = re.compile(r"^\|\s*\[[^\]]+\]\([^)]+\.md\)")
ID_RE = re.compile(r"^[A-Z]\d+-[A-Z]{1,2}$")
INVALID_FILENAME = re.compile(r'[\\/:*?"<>|]')


def validate_inputs(args):
    if not args.title.strip() or re.search(r"[\r\n|\[\]]", args.title):
        raise ValueError("标题必须是非空单行文本，不能包含表格或链接分隔符")
    datetime.date.fromisoformat(args.date)


def filename(value):
    if not value or value in (".", "..") or INVALID_FILENAME.search(value):
        raise ValueError("仅允许文件名，不允许绝对路径、目录或非法文件名字符")
    return value


def invoke(action, args):
    try:
        validate_inputs(args)
        return action(args)
    except (ValueError, OSError) as exc:
        print("[FAIL] {0}".format(exc))
        return 1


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
    if not re.fullmatch(r"M\d+(?:-[A-Z]+)?", args.stage):
        raise ValueError("阶段应形如 M9 或 M9-A")
    title = normalize_title(args.title)
    stage = args.stage
    slug = filename(args.slug.strip() if args.slug else default_slug(title))
    file_name = "iTime-{0}实施计划.md".format(slug)
    target = common.contained_path(common.PLAN_DIR, file_name)
    readme = common.contained_path(common.PLAN_DIR, "README.md")
    template = common.contained_path(common.TEMPLATE_DIR, "计划.md")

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
    plan_index.replace_table(index_text, plan_index.rows())  # 写入前验证索引标记。

    if args.dry_run:
        print("[DRY-RUN] 创建 {0}".format(common.rel(target)))
        print("[DRY-RUN] 登记索引 {0}".format(common.rel(readme)))
        return 0

    with target.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(content)
    index_text = plan_index.replace_table(index_text, plan_index.rows())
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
    log_name = filename(args.log)
    if not log_name.endswith(".md") or log_name in ("README.md", "iTime-产品验收清单.md"):
        raise ValueError("日志必须是验收目录中的 Markdown 日志文件")
    log_path = common.contained_path(common.LOG_DIR, log_name)
    template = common.contained_path(common.TEMPLATE_DIR, "日志条目.md")
    if not log_path.exists():
        print("[FAIL] 日志文件不存在：{0}".format(common.rel(log_path)))
        return 1
    if not template.exists():
        print("[FAIL] 缺少模板 `doc/规范/模板/日志条目.md`")
        return 1

    heading = "## {0}：{1}".format(args.id, args.title.strip())
    current = common.read_text(log_path)
    if re.search(r"^## " + re.escape(args.id) + r"(?=[：:\s])", current, re.M):
        print("[FAIL] 日志条目已存在：{0}".format(heading))
        return 1

    body = ""
    if args.body_file:
        source = Path(args.body_file)
        if source.is_absolute():
            raise ValueError("正文文件应使用仓库内相对路径")
        source = common.contained_path(common.ROOT, source)
        parts = source.relative_to(common.ROOT.resolve()).parts
        if (source.suffix.lower() not in (".md", ".txt")
                or any(part.startswith(".") and part != ".tmp" for part in parts)):
            raise ValueError("正文只允许仓库内非秘密目录的 .md/.txt 文件（可使用 .tmp/）")
        body = common.read_text(source).strip()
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
    print("已生成草稿；填写真实验证与证据后移除 ai-log:draft 标记，再运行 `python scripts/ai/cli.py docs`。")
    return 0


def main_new_plan(argv=None):
    parser = argparse.ArgumentParser(description="按模板创建计划并登记索引")
    parser.add_argument("--stage", required=True, help="阶段，如 M9")
    parser.add_argument("--title", required=True, help="计划标题，如 'Android 离线同步'")
    parser.add_argument("--slug", help="文件名中的主题，默认从标题生成")
    parser.add_argument("--date", default=today(), help="更新日期，默认今天")
    parser.add_argument("--dry-run", action="store_true")
    return invoke(create_plan, parser.parse_args(argv if argv is not None else sys.argv[1:]))


def main_log_entry(argv=None):
    parser = argparse.ArgumentParser(description="按模板追加验收日志")
    parser.add_argument("--id", required=True, help="日志编号，如 M9-A")
    parser.add_argument("--title", required=True, help="日志标题")
    parser.add_argument("--body", help="实际完成内容，多行用分号或换行")
    parser.add_argument("--body-file", help="从文件读取实际完成内容")
    parser.add_argument("--log", default="iTime-Web实施与验证.md", help="日志文件名")
    parser.add_argument("--date", default=today(), help="日期，默认今天")
    parser.add_argument("--dry-run", action="store_true")
    return invoke(append_log, parser.parse_args(argv if argv is not None else sys.argv[1:]))
