"""DOC-05：检查 Markdown 相对链接、图片路径与标题锚点。"""

import argparse
import re
import sys
from pathlib import Path
from urllib.parse import unquote

import common

SKIP_LINK_DIRS = {"模板", "site-packages"}


def check_file(path):
    errors = []
    warnings = []
    text = common.read_text(path)
    for line, target, is_image in common.iter_links(text):
        parsed = common.link_target(target)
        if parsed is None:
            continue
        raw_path, anchor = parsed
        if not raw_path and not anchor:
            continue
        if raw_path.startswith("/"):
            errors.append(
                "{0}:{1}: 绝对路径链接 `{2}`；请改为仓库相对路径（DOC-05）".format(
                    common.rel(path), line, target
                )
            )
            continue
        if not raw_path:
            if not common.anchor_exists(path, anchor):
                errors.append(
                    "{0}:{1}: 同文件锚点不存在 `#{2}`（DOC-05）".format(
                        common.rel(path), line, anchor
                    )
                )
            continue
        resolved = (path.parent / unquote(raw_path)).resolve()
        try:
            resolved.relative_to(common.ROOT)
        except ValueError:
            errors.append(
                "{0}:{1}: 链接指向仓库外 `{2}`；证据文件不入库时应写成行内代码（DOC-05）".format(
                    common.rel(path), line, target
                )
            )
            continue
        if not resolved.exists():
            errors.append(
                "{0}:{1}: 链接目标不存在 `{2}`（DOC-05）".format(
                    common.rel(path), line, raw_path
                )
            )
            continue
        if resolved.is_dir():
            continue
        if is_image:
            continue
        if anchor and resolved.suffix.lower() == ".md":
            if not common.anchor_exists(resolved, anchor):
                errors.append(
                    "{0}:{1}: 锚点不存在 `{2}#{3}`（DOC-05）".format(
                        common.rel(path), line, raw_path, anchor
                    )
                )
        elif anchor and resolved.suffix.lower() != ".md":
            warnings.append(
                "{0}:{1}: 非 Markdown 文件带锚点 `{2}`".format(
                    common.rel(path), line, target
                )
            )
    return errors, warnings


def main(argv=None):
    parser = argparse.ArgumentParser(description="检查 Markdown 链接与锚点")
    parser.add_argument("--verbose", action="store_true", help="显示检查文件数")
    args = parser.parse_args(argv if argv is not None else sys.argv[1:])

    errors = []
    warnings = []
    files = 0
    external = 0
    for path in common.iter_markdown():
        if set(path.parts) & SKIP_LINK_DIRS:
            continue
        files += 1
        text = common.read_text(path)
        for _line, target, _image in common.iter_links(text):
            if common.link_target(target) is None and re.match(
                r"^(https?|mailto):", target
            ):
                external += 1
        file_errors, file_warnings = check_file(path)
        errors.extend(file_errors)
        warnings.extend(file_warnings)

    if args.verbose:
        print(
            "已检查 {0} 个 Markdown 文件，跳过 {1} 个外部链接（DOC-05）。".format(
                files, external
            )
        )
    return common.report(errors, warnings, "链接检查")


if __name__ == "__main__":
    sys.exit(main())
