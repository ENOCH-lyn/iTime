"""从计划元数据生成/校验 doc/计划/README.md 索引表。"""

import argparse
import re
import sys
from pathlib import Path

import check_docs
import common

START = "<!-- plans:start -->"
END = "<!-- plans:end -->"
TABLE_HEADER = [
    "| 计划 | 阶段 | 状态 | 证据 |",
    "| --- | --- | --- | --- |",
]


LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")


def first_evidence(text):
    for match in LINK_RE.finditer(common.mask_code(text)):
        label, target = match.group(1), match.group(2).strip()
        parsed = common.link_target(target)
        if parsed is None:
            continue
        path, _anchor = parsed
        if "验收/" in path or "需求/" in path:
            return "[{0}]({1})".format(label, target)
    return "—"


def rows():
    items = []
    for path in check_docs.plan_files():
        text = common.read_text(path)
        meta = check_docs.META_RE.search(text)
        if not meta:
            status = "无状态"
            stage = "—"
        else:
            status = meta.group("status")
            stage = meta.group("stage").strip()
        evidence = first_evidence(text)
        items.append((stage, path.name, status, evidence))
    items.sort(key=lambda item: (item[0], item[1]))
    lines = list(TABLE_HEADER)
    for stage, name, status, evidence in items:
        lines.append(
            "| [{0}]({1}) | {2} | {3} | {4} |".format(name, name.replace(" ", "%20"), stage, status, evidence)
        )
    return "\n".join(lines)


def replace_table(readme_text, table):
    if START not in readme_text or END not in readme_text:
        raise ValueError("README 缺少 {0} / {1} 标记".format(START, END))
    before, rest = readme_text.split(START, 1)
    _old, after = rest.split(END, 1)
    return before + START + "\n\n" + table + "\n\n" + END + after


def main(argv=None):
    parser = argparse.ArgumentParser(description="生成或校验计划索引")
    parser.add_argument("--write", action="store_true", help="写回 README")
    args = parser.parse_args(argv if argv is not None else sys.argv[1:])

    readme = common.PLAN_DIR / "README.md"
    if not readme.exists():
        print("[FAIL] 缺少 {0}".format(common.rel(readme)))
        return 1
    text = common.read_text(readme)
    try:
        expected = replace_table(text, rows())
    except ValueError as exc:
        print("[FAIL] {0}".format(exc))
        return 1

    if args.write:
        if expected == text:
            print("计划索引已是最新。")
            return 0
        with readme.open("w", encoding="utf-8", newline="\n") as stream:
            stream.write(expected)
        print("已更新 {0}".format(common.rel(readme)))
        return 0

    if expected != text:
        print("[FAIL] DOC-07: 计划索引与计划元数据不一致，运行 `python scripts/ai/cli.py plan-index --write`")
        return 1
    print("计划索引与元数据一致。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
