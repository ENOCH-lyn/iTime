"""DOC-01..DOC-07：检查计划、日志、索引与档案的结构和分离规则。"""

import argparse
import datetime
import re
import sys
from pathlib import Path

import common

PLAN_STATUSES = ["未开始", "进行中", "已完成", "已移出范围", "已阻塞"]
REQUIRED_SECTIONS = ["## 1. 背景", "## 2. 任务", "## 3. 完成情况"]
PLAN_MAX_LINES = 100
PLAN_WARN_LINES = 80

META_RE = re.compile(
    r"^状态：\s*(?P<status>"
    + "|".join(PLAN_STATUSES)
    + r")\s*｜\s*阶段：\s*(?P<stage>[^｜\n]+?)\s*｜\s*更新：\s*(?P<date>\d{4}-\d{2}-\d{2})\s*$",
    re.M,
)
COMMAND_LINE_RE = re.compile(
    r"^(?:cd\s|uv\s|pnpm\s|git\s|docker\s|python\s+scripts/)", re.M
)
LOG_HEADING_RE = re.compile(r"^## (?:M\d+[^：]*|20\d{2}-\d{2}-\d{2})")
DATE_RE = re.compile(r"更新：\s*\d{4}-\d{2}-\d{2}")


def plan_files():
    if not common.PLAN_DIR.exists():
        return []
    return sorted(
        path
        for path in common.PLAN_DIR.glob("*.md")
        if path.name != "README.md"
    )


def validate_plan(path):
    errors = []
    warnings = []
    text = common.read_text(path)
    lines = text.splitlines()
    name = common.rel(path)

    if not lines or not lines[0].startswith("# iTime"):
        errors.append("DOC-02: `{0}` 标题应为 `# iTime ...`".format(name))

    metadata = META_RE.search(text)
    status = None
    if not metadata:
        errors.append(
            "DOC-02: `{0}` 缺少元数据行 `状态：… ｜ 阶段：… ｜ 更新：YYYY-MM-DD`".format(
                name
            )
        )
    else:
        status = metadata.group("status")
        try:
            datetime.date.fromisoformat(metadata.group("date"))
        except ValueError:
            errors.append("DOC-02: `{0}` 更新日期不是有效日期".format(name))

    for section in REQUIRED_SECTIONS:
        if not any(line.strip() == section for line in lines):
            errors.append("DOC-01: `{0}` 缺少章节 `{1}`".format(name, section))

    if common.FENCE_RE.search(text):
        errors.append("DOC-01: `{0}` 含围栏代码块；代码/命令应移入脚本或档案".format(name))
    commands = COMMAND_LINE_RE.findall(text)
    if commands:
        errors.append(
            "DOC-01: `{0}` 含命令行正文（{1} 处）；改为脚本入口或写入日志".format(
                name, len(commands)
            )
        )
    if len(lines) > PLAN_MAX_LINES:
        errors.append(
            "DOC-01: `{0}` 有 {1} 行，超过计划 {2} 行上限".format(
                name, len(lines), PLAN_MAX_LINES
            )
        )
    elif len(lines) > PLAN_WARN_LINES:
        warnings.append(
            "DOC-01: `{0}` 有 {1} 行，建议压缩到 {2} 行内".format(
                name, len(lines), PLAN_WARN_LINES
            )
        )

    evidence_links = []
    for _line, target, _is_image in common.iter_links(text):
        parsed = common.link_target(target)
        if parsed is None:
            continue
        target_path, anchor = parsed
        if (
            "验收/" in target_path
            or "需求/" in target_path
            or "测试执行记录" in target_path
        ):
            evidence_links.append((target_path, anchor))
    def real_log_anchor(target, anchor):
        try:
            resolved = common.contained_path(common.ROOT, path.parent / target)
            resolved.relative_to(common.LOG_DIR.resolve())
        except ValueError:
            return False
        return bool(
            anchor and resolved.is_file() and resolved.suffix == ".md"
            and resolved.name not in LOG_EXCLUDE
            and common.anchor_exists(resolved, anchor)
        )

    if status == "已完成" and not any(
        real_log_anchor(target, anchor) for target, anchor in evidence_links
    ):
        errors.append(
            "DOC-02: `{0}` 状态为已完成，但缺少验收日志锚点".format(name)
        )
    if status == "已移出范围" and not any(
        "需求/" in path or "验收/" in path for path, _anchor in evidence_links
    ):
        errors.append(
            "DOC-02: `{0}` 状态为已移出范围，但缺少范围决定链接".format(name)
        )

    archive = common.ARCHIVE_DIR / "实施细目" / path.name
    if archive.exists() and archive.name not in text:
        errors.append(
            "DOC-06: `{0}` 存在历史细目 `{1}`，计划应链接到档案".format(
                name, common.rel(archive)
            )
        )

    return errors, warnings, status


def check_plan_index():
    import plan_index

    errors = []
    readme = common.PLAN_DIR / "README.md"
    if not readme.exists():
        return ["DOC-07: 缺少计划索引 `doc/计划/README.md`"]
    text = common.read_text(readme)
    try:
        if text != plan_index.replace_table(text, plan_index.rows()):
            errors.append("DOC-07: 计划索引过期；运行 `python scripts/ai/cli.py plan-index --write`")
    except ValueError as exc:
        errors.append("DOC-07: {0}".format(exc))
    for path in plan_files():
        if path.name not in text:
            errors.append(
                "DOC-07: 计划 `{0}` 未登记到 `doc/计划/README.md`".format(path.name)
            )
    for _line, target, _is_image in common.iter_links(text):
        parsed = common.link_target(target)
        if parsed is None:
            continue
        target_path, _anchor = parsed
        if not target_path.endswith(".md"):
            continue
        resolved = (readme.parent / target_path).resolve()
        if not resolved.exists():
            errors.append(
                "DOC-07: 计划索引链接不存在 `{0}`".format(target_path)
            )
    return errors


LOG_EXCLUDE = {"README.md", "iTime-产品验收清单.md"}


def validate_log_entries(text, name):
    errors = []
    ids = re.findall(r"^## ([A-Z]\d+-[A-Z]+)(?=[：:\s])", text, re.M)
    if len(ids) != len(set(ids)):
        errors.append("DOC-03: `{0}` 存在重复日志编号".format(name))
    for section in re.split(r"(?=^## )", text, flags=re.M):
        if "<!-- ai-log:draft -->" in section:
            errors.append("DOC-03: `{0}` 存在未填写的日志草稿".format(name))
        if "<!-- ai-log:v1 -->" not in section:
            continue  # 历史日志保留原貌；新模板执行明确结构检查。
        required = ["- 日期：", "- 提交：", "- 环境：", "- 范围：", "实际完成：",
                    "验证命令与结果：", "| 命令 | 实际结果 | 范围 |", "证据：", "- 未完成或限制："]
        if any(field not in section for field in required):
            errors.append("DOC-03: `{0}` 新日志缺少必需字段".format(name))
        if re.search(r"{{|（填写|（只写|（操作系统|（本次实际|（覆盖范围|（通过/失败|（没有就", section):
            errors.append("DOC-03: `{0}` 新日志仍含模板占位内容".format(name))
    return errors


def check_logs():
    errors = []
    warnings = []
    if not common.LOG_DIR.exists():
        return ["DOC-07: 缺少验收日志目录"], warnings
    readme = common.LOG_DIR / "README.md"
    if not readme.exists():
        return ["DOC-07: 缺少日志索引 `doc/验收/README.md`"], warnings
    index_text = common.read_text(readme)

    for path in sorted(common.LOG_DIR.glob("*.md")):
        if path.name in LOG_EXCLUDE:
            continue
        text = common.read_text(path)
        name = common.rel(path)
        errors.extend(validate_log_entries(text, name))
        if path.name not in index_text:
            errors.append(
                "DOC-07: 日志 `{0}` 未登记到 `doc/验收/README.md`".format(path.name)
            )
        if not DATE_RE.search(text[:500]):
            errors.append("DOC-03: `{0}` 开头缺少 `更新：YYYY-MM-DD`".format(name))
        section_anchors = {}
        for line in text.splitlines():
            if line.startswith("## "):
                anchor = common.slugify(line[3:].strip())
                section_anchors[anchor] = section_anchors.get(anchor, 0) + 1
        duplicates = [key for key, count in section_anchors.items() if count > 1]
        if duplicates:
            errors.append(
                "DOC-03: `{0}` 存在重复章节锚点：{1}".format(
                    name, "、".join(sorted(duplicates)[:5])
                )
            )
        if path.name != "iTime-Web实施与验证.md":
            for line in text.splitlines():
                if line.startswith("## ") and not LOG_HEADING_RE.match(line):
                    warnings.append(
                        "DOC-03: `{0}` 章节标题 `{1}` 建议以 `M<阶段>-<编号>：` 或日期开头".format(
                            name, line.strip()
                        )
                    )
                    break
    return errors, warnings


def check_archives():
    errors = []
    if not common.ARCHIVE_DIR.exists():
        return errors
    for path in sorted(common.ARCHIVE_DIR.rglob("*.md")):
        text = common.read_text(path)
        head = "\n".join(text.splitlines()[:4])
        if "> 档案：" not in head:
            errors.append(
                "DOC-06: 档案 `{0}` 缺少 `> 档案：` 横幅".format(common.rel(path))
            )
    return errors


def check_plan_locations():
    errors = []
    for path in sorted(common.DOC.rglob("*实施计划.md")):
        parts = path.relative_to(common.DOC).parts
        if parts[:1] in (("计划",), ("档案",)):
            continue
        errors.append(
            "DOC-01: 计划文档出现在 `doc/计划/` 之外：`{0}`".format(common.rel(path))
        )
    return errors


def main(argv=None):
    parser = argparse.ArgumentParser(description="检查计划/日志结构与分离")
    parser.add_argument("--verbose", action="store_true", help="显示计划状态统计")
    args = parser.parse_args(argv if argv is not None else sys.argv[1:])

    errors = []
    warnings = []
    counts = {}
    for path in plan_files():
        plan_errors, plan_warnings, status = validate_plan(path)
        errors.extend(plan_errors)
        warnings.extend(plan_warnings)
        counts[status or "无状态"] = counts.get(status or "无状态", 0) + 1

    errors.extend(check_plan_index())
    log_errors, log_warnings = check_logs()
    errors.extend(log_errors)
    warnings.extend(log_warnings)
    errors.extend(check_archives())
    errors.extend(check_plan_locations())

    if args.verbose:
        summary = "、".join(
            "{0} {1}".format(key, value) for key, value in sorted(counts.items())
        )
        print("计划 {0} 份（{1}）。".format(len(plan_files()), summary))
    return common.report(errors, warnings, "文档结构检查")


if __name__ == "__main__":
    sys.exit(main())
