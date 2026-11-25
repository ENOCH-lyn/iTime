"""F-01..F-06：仓库文件卫生、编码、秘密与本机路径检查。"""

import argparse
import re
import sys
from pathlib import Path

import common

REQUIRED_FILES = [
    "README.md",
    "AGENTS.md",
    "LICENSE",
    ".env.example",
    "compose.yaml",
    "doc/README.md",
    "doc/规范/AI控制层规范.md",
    "doc/规范/代码与文件规范.md",
    "scripts/ai/cli.py",
    ".editorconfig",
    ".gitattributes",
]

FORBIDDEN_PARTS = {
    ".local",
    ".credentials",
    "node_modules",
    ".venv",
    "dist",
    "build",
    "__pycache__",
    "test-results",
    "playwright-report",
    "performance-results",
    "recovery-results",
}

FORBIDDEN_SUFFIXES = {
    ".pem",
    ".key",
    ".p12",
    ".p8",
    ".keystore",
    ".jks",
    ".log",
    ".apk",
    ".aab",
}

FORBIDDEN_NAMES = {"credentials.json", "hosts.yml"}

SECRET_PATTERNS = [
    (
        re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"),
        "私钥内容",
    ),
    (re.compile(r"\bsk-[A-Za-z0-9]{24,}\b"), "OpenAI 风格密钥"),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b"), "GitHub token"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "AWS access key"),
    (re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"), "Slack token"),
]

LOCAL_PATH_PATTERNS = [
    (re.compile(r"(?:^|[^A-Za-z])[A-Za-z]:\\"), "Windows 本机绝对路径"),
    (re.compile(r"/Users/[A-Za-z0-9._-]+/"), "macOS 本机绝对路径"),
    (re.compile(r"/home/[A-Za-z0-9._-]+/"), "Linux 本机绝对路径"),
]

MAX_BYTES = 2 * 1024 * 1024


def tracked_files():
    tracked = common.git_tracked_files(include_untracked=True)
    if tracked is not None:
        return tracked, "git 索引 + 未忽略的新文件"
    files = []
    for path in common.ROOT.rglob("*"):
        if not path.is_file() or path.suffix.lower() == ".pyc":
            continue
        if set(path.relative_to(common.ROOT).parts) & common.SKIP_DIRS:
            continue
        files.append(path.relative_to(common.ROOT).as_posix())
    return files, "文件系统（未找到可用 git）"


def is_text(path):
    suffix = path.suffix.lower()
    if suffix in common.TEXT_SUFFIXES:
        return True
    return suffix == "" and path.name in {
        "LICENSE",
        ".gitignore",
        ".dockerignore",
        ".gitattributes",
        ".editorconfig",
    }


def check_repo():
    errors = []
    warnings = []
    tracked, source = tracked_files()

    for required in REQUIRED_FILES:
        if not (common.ROOT / required).exists():
            errors.append("F-01: 缺少必需文件 `{0}`".format(required))

    tracked_set = set(tracked)
    for name in tracked:
        path = common.ROOT / name
        parts = set(Path(name).parts)
        lower_name = path.name.lower()

        if parts & FORBIDDEN_PARTS:
            errors.append("F-02: 禁止入库的路径 `{0}`".format(name))
            continue
        if (lower_name == ".env" or lower_name.startswith(".env.")) and lower_name != ".env.example":
            if not lower_name.endswith(".example"):
                errors.append("F-02: 本地配置不应入库 `{0}`".format(name))
        if lower_name in FORBIDDEN_NAMES or (
            lower_name.startswith("service-account") and lower_name.endswith(".json")
        ):
            errors.append("F-02: 凭据文件不应入库 `{0}`".format(name))
        if path.suffix.lower() in FORBIDDEN_SUFFIXES:
            errors.append("F-02: 生成或凭据文件不应入库 `{0}`".format(name))
            continue

        if not path.exists():
            errors.append("F-02: 索引中的文件在磁盘缺失 `{0}`".format(name))
            continue
        try:
            size = path.stat().st_size
        except OSError as exc:
            errors.append("F-04: 无法读取 `{0}`：{1}".format(name, exc))
            continue
        if size > MAX_BYTES:
            errors.append(
                "F-04: `{0}` 大小 {1:.1f} MB，超过 2 MB 上限".format(
                    name, size / 1024 / 1024
                )
            )

        if not is_text(path):
            continue
        try:
            raw = path.read_bytes()
        except OSError as exc:
            errors.append("F-03: 无法读取 `{0}`：{1}".format(name, exc))
            continue
        if raw.startswith(b"\xef\xbb\xbf"):
            errors.append("F-03: `{0}` 含有 UTF-8 BOM".format(name))
        if path.suffix.lower() != ".bat" and b"\r" in raw:
            errors.append("F-03: `{0}` 应使用 LF 换行".format(name))
        if raw and not raw.endswith(b"\n"):
            errors.append("F-03: `{0}` 缺少文件末尾换行".format(name))
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            errors.append("F-03: `{0}` 不是合法 UTF-8".format(name))
            continue

        if re.search(r"^(?:<{7} |={7}$|>{7} )", text, re.M):
            errors.append("F-03: `{0}` 含未解决的 Git 合并冲突标记".format(name))

        for pattern, label in SECRET_PATTERNS:
            if pattern.search(text):
                errors.append("F-05: `{0}` 疑似包含{1}".format(name, label))

        if name.startswith("doc/") and not name.startswith("doc/档案/"):
            for pattern, label in LOCAL_PATH_PATTERNS:
                for match in pattern.finditer(text):
                    line = text.count("\n", 0, match.start()) + 1
                    errors.append(
                        "F-06: `{0}:{1}` 含{2}；请改为相对路径或行内说明".format(
                            name, line, label
                        )
                    )

    if tracked_set and "AGENTS.md" not in tracked_set:
        warnings.append("AGENTS.md 未纳入 Git 索引")
    print("文件检查来源：{0}，共 {1} 个文件。".format(source, len(tracked)))
    return errors, warnings


def main(argv=None):
    parser = argparse.ArgumentParser(description="检查仓库文件规范")
    parser.parse_args(argv if argv is not None else sys.argv[1:])
    errors, warnings = check_repo()
    return common.report(errors, warnings, "文件检查")


if __name__ == "__main__":
    sys.exit(main())
