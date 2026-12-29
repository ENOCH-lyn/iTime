"""控制层脚本自测：锚点、链接、计划结构。"""

import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import check_docs  # noqa: E402
import check_links  # noqa: E402
import common  # noqa: E402

VALID_PLAN = """# iTime 示例实施计划

状态：已完成 ｜ 阶段：M9 ｜ 更新：2026-11-19

## 1. 背景

示例背景。

## 2. 任务

| 编号 | 任务 | 交付物 | 状态 |
| --- | --- | --- | --- |
| T1 | 示例任务 | 示例交付物 | 已完成 |

## 3. 完成情况

- 证据：[示例日志](../验收/iTime-Web实施与验证.md#m1-a服务运行基础)
"""


class SlugTests(unittest.TestCase):
    def test_basic_heading(self):
        self.assertEqual(common.slugify("M1-A：服务运行基础"), "m1-a服务运行基础")

    def test_spaces_and_punctuation(self):
        self.assertEqual(
            common.slugify("M7-BQ：Material 3 界面重写"),
            "m7-bqmaterial-3-界面重写",
        )

    def test_parentheses_removed(self):
        self.assertEqual(
            common.slugify("M7-J：Chat-first 单栏导航与范围收敛（S1）"),
            "m7-jchat-first-单栏导航与范围收敛s1",
        )

    def test_duplicate_headings_get_suffix(self):
        text = "## 重复\n\n## 重复\n"
        self.assertIn("重复", common.anchors(text))
        self.assertIn("重复-1", common.anchors(text))


class LinkMaskTests(unittest.TestCase):
    def test_link_inside_code_is_ignored(self):
        text = "正文\n\n```\n[坏](missing.md)\n```\n\n`[坏](missing.md)`\n"
        self.assertEqual(list(common.iter_links(text)), [])

    def test_link_line_number(self):
        text = "第一行\n[目标](a.md)\n"
        links = list(common.iter_links(text))
        self.assertEqual(links[0][0], 2)
        self.assertEqual(links[0][1], "a.md")

    def test_external_and_placeholder_skipped(self):
        self.assertIsNone(common.link_target("https://example.com/a"))
        self.assertIsNone(common.link_target("{{PLACEHOLDER}}"))


class PlanValidationTests(unittest.TestCase):
    def setUp(self):
        base = common.ROOT / ".tmp"
        base.mkdir(exist_ok=True)
        temporary = tempfile.TemporaryDirectory(dir=str(base))
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        self.temp = root / "计划"
        self.temp.mkdir()
        log = root / "验收"
        log.mkdir()
        (log / "iTime-Web实施与验证.md").write_text("## M1-A：服务运行基础\n", encoding="utf-8")
        patcher = mock.patch.object(common, "LOG_DIR", log)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.plan = self.temp / "iTime-示例实施计划.md"

    def write(self, text):
        self.plan.write_text(text, encoding="utf-8")

    def test_valid_plan(self):
        self.write(VALID_PLAN)
        errors, _warnings, status = check_docs.validate_plan(self.plan)
        self.assertEqual(status, "已完成")
        self.assertFalse([item for item in errors if "DOC-01" in item or "DOC-02" in item])

    def test_code_fence_rejected(self):
        self.write(VALID_PLAN + "\n```bash\nuv run pytest\n```\n")
        errors, _warnings, _status = check_docs.validate_plan(self.plan)
        self.assertTrue(any("DOC-01" in item and "代码块" in item for item in errors))

    def test_command_line_rejected(self):
        self.write(VALID_PLAN + "\nuv run pytest -q\n")
        errors, _warnings, _status = check_docs.validate_plan(self.plan)
        self.assertTrue(any("DOC-01" in item and "命令" in item for item in errors))

    def test_missing_section_rejected(self):
        self.write(VALID_PLAN.replace("## 3. 完成情况", "## 3. 结果"))
        errors, _warnings, _status = check_docs.validate_plan(self.plan)
        self.assertTrue(any("DOC-01" in item and "完成情况" in item for item in errors))

    def test_completed_without_evidence_rejected(self):
        text = VALID_PLAN.replace(
            "- 证据：[示例日志](../验收/iTime-Web实施与验证.md#m1-a服务运行基础)",
            "- 证据：无",
        )
        self.write(text)
        errors, _warnings, _status = check_docs.validate_plan(self.plan)
        self.assertTrue(any("DOC-02" in item and "锚点" in item for item in errors))


class LinkCheckTests(unittest.TestCase):
    def setUp(self):
        base = common.ROOT / ".tmp"
        base.mkdir(exist_ok=True)
        self.temp = Path(tempfile.mkdtemp(dir=str(base)))
        (self.temp / "target.md").write_text("## 存在章节\n", encoding="utf-8")
        self.page = self.temp / "page.md"

    def tearDown(self):
        for path in sorted(self.temp.rglob("*"), reverse=True):
            if path.is_file():
                path.unlink()
        self.temp.rmdir()

    def test_valid_file_and_anchor(self):
        self.page.write_text(
            "[目标](target.md#存在章节)\n", encoding="utf-8"
        )
        errors, _warnings = check_links.check_file(self.page)
        self.assertEqual(errors, [])

    def test_missing_anchor(self):
        self.page.write_text("[目标](target.md#不存在)\n", encoding="utf-8")
        errors, _warnings = check_links.check_file(self.page)
        self.assertTrue(any("锚点不存在" in item for item in errors))

    def test_missing_file(self):
        self.page.write_text("[目标](missing.md)\n", encoding="utf-8")
        errors, _warnings = check_links.check_file(self.page)
        self.assertTrue(any("目标不存在" in item for item in errors))


if __name__ == "__main__":
    unittest.main()
