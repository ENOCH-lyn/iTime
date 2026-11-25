"""AI 控制层脚本的共享工具；仅使用 Python 3.9+ 标准库。"""

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[2]
DOC = ROOT / "doc"
PLAN_DIR = DOC / "计划"
LOG_DIR = DOC / "验收"
ARCHIVE_DIR = DOC / "档案"
SPEC_DIR = DOC / "规范"
TEMPLATE_DIR = SPEC_DIR / "模板"

SKIP_DIRS = {
    ".git",
    ".tmp",
    ".venv",
    "node_modules",
    "dist",
    "build",
    "test-results",
    "playwright-report",
    "performance-results",
    "recovery-results",
}

TEXT_SUFFIXES = {
    ".md",
    ".py",
    ".ts",
    ".vue",
    ".js",
    ".css",
    ".html",
    ".json",
    ".yaml",
    ".yml",
    ".toml",
    ".sh",
    ".ps1",
    ".kts",
    ".kt",
    ".xml",
    ".gradle",
    ".properties",
    ".txt",
    ".example",
    ".gitignore",
    ".dockerignore",
    ".editorconfig",
    ".bat",
}

HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$", re.M)
FENCE_RE = re.compile(r"^\s*(```|~~~)", re.M)
LINK_RE = re.compile(
    r"!?\[[^\]]*\]\(\s*(?:<([^>\n]+)>|([^)\s>]+))(?:\s+[\"'][^\"']*[\"'])?\s*\)"
)
SCHEME_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")


def read_text(path):
    return Path(path).read_text(encoding="utf-8")


def contained_path(base, value):
    """解析相对路径，拒绝越界及指向仓库外的符号链接。"""
    base = Path(base).resolve()
    target = (base / value).resolve()
    target.relative_to(base)
    target.relative_to(ROOT.resolve())
    return target


def rel(path):
    try:
        return Path(path).resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return Path(path).as_posix()


def iter_markdown(include_archive=True):
    for path in sorted(ROOT.rglob("*.md")):
        parts = set(path.relative_to(ROOT).parts)
        if parts & SKIP_DIRS:
            continue
        if not include_archive and ARCHIVE_DIR in path.parents:
            continue
        yield path


def mask_code(text):
    """把围栏代码块与行内代码替换为等长空格，保留换行与行号。"""
    masked = []
    in_fence = False
    for line in text.splitlines(keepends=True):
        if FENCE_RE.match(line):
            in_fence = not in_fence
            masked.append(re.sub(r"[^\n]", " ", line))
            continue
        if in_fence:
            masked.append(re.sub(r"[^\n]", " ", line))
        else:
            masked.append(
                re.sub(r"`[^`\n]*`", lambda match: " " * len(match.group(0)), line)
            )
    return "".join(masked)


def slugify(heading):
    """按 GitHub 标题锚点规则生成 slug，保留中文与连字符。"""
    text = re.sub(r"<[^>]+>", "", heading).strip().lower()
    text = re.sub(r"[^\w\- ]", "", text, flags=re.UNICODE)
    return text.replace(" ", "-")


def headings(text):
    visible = mask_code(text)
    originals = text.splitlines()
    for match in HEADING_RE.finditer(visible):
        line = visible.count("\n", 0, match.start())
        original = HEADING_RE.match(originals[line])
        yield original.group(1), original.group(2).strip()


def anchors(text):
    """返回 {anchor: heading}，重复标题按 GitHub 规则追加 -1、-2。"""
    counts = {}
    result = {}
    for _level, heading in headings(text):
        base = slugify(heading)
        count = counts.get(base, 0)
        counts[base] = count + 1
        anchor = base if count == 0 else "{0}-{1}".format(base, count)
        while anchor in result:
            count += 1
            anchor = "{0}-{1}".format(base, count)
        counts[base] = count + 1
        result[anchor] = heading
    return result


def iter_links(text):
    """在去除代码后的文本中产出 (行号, 原始目标, 是否图片)。"""
    visible = mask_code(text)
    for match in LINK_RE.finditer(visible):
        line = visible.count("\n", 0, match.start()) + 1
        target = (match.group(1) or match.group(2)).strip()
        yield line, target, match.group(0).startswith("!")


def link_target(target):
    """拆分链接路径与锚点，返回 (path, anchor) 或 None 表示不检查。"""
    target = target.strip()
    if not target or target.startswith("<"):
        return None
    if SCHEME_RE.match(target):
        return None
    if "{{" in target or "}}" in target:
        return None
    path, _, anchor = target.partition("#")
    path = unquote(path).strip()
    anchor = unquote(anchor).strip()
    return path, anchor


def anchor_exists(path, anchor):
    target_anchors = anchors(read_text(path))
    if anchor in target_anchors:
        return True
    lowered = {key.lower(): value for key, value in target_anchors.items()}
    return anchor.lower() in lowered


def find_git():
    candidates = []
    env_git = os.environ.get("GIT_EXECUTABLE")
    if env_git:
        candidates.append(env_git)
    which = shutil.which("git")
    if which:
        candidates.append(which)
    candidates.extend(
        [
            r"C:\Program Files\Git\cmd\git.exe",
            r"C:\Program Files (x86)\Git\cmd\git.exe",
            "/usr/bin/git",
            "/usr/local/bin/git",
        ]
    )
    for candidate in candidates:
        if not Path(candidate).exists() and not shutil.which(candidate):
            continue
        try:
            result = subprocess.run(
                [candidate, "--version"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=10,
            )
        except (OSError, subprocess.SubprocessError):
            continue
        if result.returncode == 0:
            return candidate
    return None


def git_tracked_files(include_untracked=False):
    git = find_git()
    if not git:
        return None
    command = [git, "ls-files", "-z"]
    if include_untracked:
        command += ["--cached", "--others", "--exclude-standard"]
    result = subprocess.run(
        command,
        cwd=str(ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=60,
    )
    if result.returncode != 0:
        return None
    items = result.stdout.decode("utf-8", "replace").split("\0")
    return sorted(set(item for item in items if item))


def report(errors, warnings, label):
    for warning in warnings:
        print("[WARN] " + warning)
    for error in errors:
        print("[FAIL] " + error)
    print(
        "{0}: {1} 个错误, {2} 个警告".format(label, len(errors), len(warnings))
    )
    return 1 if errors else 0


def run(main_func):
    try:
        sys.exit(main_func(sys.argv[1:]))
    except KeyboardInterrupt:
        sys.exit(130)
