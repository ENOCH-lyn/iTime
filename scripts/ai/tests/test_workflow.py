"""隔离仓库中的工作流回归：真实文件写入、失败退出与门禁联动。"""

import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import check_docs  # noqa: E402
import check_files  # noqa: E402
import common  # noqa: E402
import plan_index  # noqa: E402
import scaffold  # noqa: E402
import verify  # noqa: E402


class RepositoryTests(unittest.TestCase):
    def setUp(self):
        base = common.ROOT / ".tmp"
        base.mkdir(exist_ok=True)
        templates = {name: common.read_text(common.TEMPLATE_DIR / name)
                     for name in ("计划.md", "日志条目.md")}
        temporary = tempfile.TemporaryDirectory(dir=str(base))
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.plans = self.root / "doc" / "计划"
        self.logs = self.root / "doc" / "验收"
        template_dir = self.root / "doc" / "规范" / "模板"
        for directory in (self.plans, self.logs, template_dir):
            directory.mkdir(parents=True)
        for name, text in templates.items():
            (template_dir / name).write_text(text, encoding="utf-8")
        self.log = self.logs / "日志.md"
        self.log.write_text("# 日志\n\n更新：2026-11-25\n\n## M9-A：已有记录\n", encoding="utf-8")
        (self.plans / "README.md").write_text(
            "# 索引\n\n<!-- plans:start -->\n\n" + "\n".join(plan_index.TABLE_HEADER)
            + "\n\n<!-- plans:end -->\n", encoding="utf-8")
        patcher = mock.patch.multiple(
            common, ROOT=self.root, DOC=self.root / "doc", PLAN_DIR=self.plans,
            LOG_DIR=self.logs, TEMPLATE_DIR=template_dir)
        patcher.start()
        self.addCleanup(patcher.stop)
        output = contextlib.redirect_stdout(io.StringIO())
        output.__enter__()
        self.addCleanup(output.__exit__, None, None, None)

    def new_plan(self, *extra):
        return scaffold.main_new_plan([
            "--stage", "M9", "--title", "隔离回归", "--date", "2026-11-25", *extra])

    def append_log(self, *extra):
        return scaffold.main_log_entry([
            "--id", "M9-B", "--title", "隔离回归", "--log", "日志.md",
            "--date", "2026-11-25", *extra])

    def test_new_plan_updates_canonical_index(self):
        self.assertEqual(self.new_plan(), 0)
        self.assertEqual(check_docs.check_plan_index(), [])
        self.assertEqual(plan_index.main([]), 0)

    def test_repeat_plan_preserves_existing_content(self):
        self.assertEqual(self.new_plan(), 0)
        target = self.plans / "iTime-隔离回归实施计划.md"
        original = target.read_bytes()
        self.assertEqual(self.new_plan(), 1)
        self.assertEqual(target.read_bytes(), original)

    def test_plan_path_traversal_has_no_writes(self):
        before = (self.plans / "README.md").read_bytes()
        for slug in ("../escape", "a/../../escape", "a\\..\\escape", "C:\\escape"):
            with self.subTest(slug=slug):
                self.assertEqual(self.new_plan("--slug", slug), 1)
        self.assertEqual(list(self.plans.glob("iTime-*.md")), [])
        self.assertEqual((self.plans / "README.md").read_bytes(), before)

    def test_invalid_date_and_metadata_injection_rejected(self):
        for extra in (("--date", "2026-02-30"), ("--title", "标题\n## 注入"),
                      ("--stage", "M9\n状态：已完成"), ("--title", "标题 | 注入")):
            with self.subTest(extra=extra):
                self.assertEqual(self.new_plan(*extra), 1)

    def test_dry_run_does_not_write_plan_or_log(self):
        before = self.log.read_bytes()
        self.assertEqual(self.new_plan("--dry-run"), 0)
        self.assertEqual(self.append_log("--dry-run"), 0)
        self.assertEqual(list(self.plans.glob("iTime-*.md")), [])
        self.assertEqual(self.log.read_bytes(), before)

    def test_log_duplicate_id_with_different_title_rejected(self):
        before = self.log.read_bytes()
        self.assertEqual(self.append_log("--id", "M9-A", "--title", "不同标题"), 1)
        self.assertEqual(self.log.read_bytes(), before)

    def test_log_path_traversal_has_no_writes(self):
        other = self.root / "outside.md"
        other.write_text("unchanged\n", encoding="utf-8")
        for name in ("../../outside.md", str(other), "../验收/日志.md"):
            with self.subTest(name=name):
                self.assertEqual(self.append_log("--log", name), 1)
        self.assertEqual(other.read_text(), "unchanged\n")

    def test_body_file_outside_repository_rejected(self):
        before = self.log.read_bytes()
        self.assertEqual(self.append_log("--body-file", "../outside.txt"), 1)
        self.assertEqual(self.log.read_bytes(), before)

    def test_body_file_in_secret_directory_rejected(self):
        directory = self.root / ".local"
        directory.mkdir()
        (directory / "secret.txt").write_text("private\n", encoding="utf-8")
        self.assertEqual(self.append_log("--body-file", ".local/secret.txt"), 1)
        self.assertNotIn("private", self.log.read_text())

    def test_log_draft_cannot_pass_document_gate(self):
        self.assertEqual(self.append_log("--body", "真实完成的内容"), 0)
        errors = check_docs.validate_log_entries(self.log.read_text(encoding="utf-8"), "日志.md")
        self.assertTrue(any("草稿" in error for error in errors))
        self.assertTrue(any("占位" in error for error in errors))
        self.assertNotIn("](", self.log.read_text(encoding="utf-8"))

    def test_hand_written_duplicate_log_ids_detected(self):
        text = "## M9-A：第一条\n\n## M9-A：不同标题\n"
        self.assertTrue(check_docs.validate_log_entries(text, "日志.md"))

    def test_new_log_missing_fields_detected(self):
        self.assertTrue(check_docs.validate_log_entries("## M9-A：测试\n<!-- ai-log:v1 -->\n", "日志.md"))

    def test_index_stale_status_blocks_docs(self):
        self.assertEqual(self.new_plan(), 0)
        target = self.plans / "iTime-隔离回归实施计划.md"
        target.write_text(target.read_text(encoding="utf-8").replace("未开始", "进行中"), encoding="utf-8")
        self.assertTrue(any("过期" in error for error in check_docs.check_plan_index()))
        self.assertEqual(plan_index.main(["--write"]), 0)
        self.assertEqual(check_docs.check_plan_index(), [])

    def completed_plan(self, evidence):
        self.assertEqual(self.new_plan(), 0)
        target = self.plans / "iTime-隔离回归实施计划.md"
        text = target.read_text(encoding="utf-8").replace("未开始", "已完成")
        target.write_text(text + "\n- 证据：[日志](" + evidence + ")\n", encoding="utf-8")
        return check_docs.validate_plan(target)[0]

    def test_completed_plan_requires_existing_log_anchor(self):
        self.assertEqual(self.completed_plan("../验收/日志.md#m9-a已有记录"), [])

    def test_completed_plan_rejects_log_without_anchor(self):
        self.assertTrue(any("锚点" in error for error in self.completed_plan("../验收/日志.md")))

    def test_completed_plan_rejects_nonexistent_anchor(self):
        self.assertTrue(self.completed_plan("../验收/日志.md#missing"))

    def test_completed_plan_rejects_acceptance_checklist(self):
        (self.logs / "iTime-产品验收清单.md").write_text("## 清单\n", encoding="utf-8")
        self.assertTrue(self.completed_plan("../验收/iTime-产品验收清单.md#清单"))

    def test_symlink_outside_log_directory_rejected(self):
        outside = self.root / "outside.md"
        outside.write_text("original\n", encoding="utf-8")
        try:
            (self.logs / "跳转.md").symlink_to(outside)
        except OSError:
            self.skipTest("当前系统不允许创建符号链接")
        self.assertEqual(self.append_log("--log", "跳转.md"), 1)
        self.assertEqual(outside.read_text(), "original\n")

    def file_errors(self, name, data):
        target = self.root / name
        target.write_bytes(data)
        with mock.patch.object(check_files, "REQUIRED_FILES", []), mock.patch.object(
                check_files, "tracked_files", return_value=([name], "隔离测试")):
            return check_files.check_repo()[0]

    def test_bare_dotenv_rejected(self):
        self.assertTrue(any("F-02" in error for error in self.file_errors(".env", b"KEY=value\n")))

    def test_crlf_in_python_rejected(self):
        self.assertTrue(any("LF" in error for error in self.file_errors("sample.py", b"x = 1\r\n")))

    def test_missing_final_newline_rejected(self):
        self.assertTrue(any("末尾" in error for error in self.file_errors("sample.py", b"x = 1")))

    def test_batch_crlf_allowed(self):
        self.assertEqual(self.file_errors("sample.bat", b"@echo off\r\n"), [])

    def test_merge_conflict_markers_rejected(self):
        data = b"<<<<<<< HEAD\nold\n=======\nnew\n>>>>>>> origin/main\n"
        self.assertTrue(any("合并冲突" in error for error in self.file_errors("sample.md", data)))

    def test_untracked_nonignored_file_scanned(self):
        with mock.patch.object(common, "git_tracked_files", return_value=["new.py"]) as files:
            self.assertEqual(check_files.tracked_files()[0], ["new.py"])
            files.assert_called_once_with(include_untracked=True)

    @unittest.skipUnless(os.name == "nt", "仅 Windows 批处理入口")
    def test_windows_batch_executes_and_propagates_failure(self):
        (self.root / "web").mkdir()
        command = self.root / "verification entry.cmd"
        command.write_bytes(b"@exit /b 7\r\n")
        self.assertEqual(verify.run_command("Windows entry", [str(command)], "web"), 7)


class VerificationTests(unittest.TestCase):
    def test_dry_run_never_claims_passed(self):
        for target in ("server", "all", "files", "links"):
            with self.subTest(target=target), contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(verify.main([target, "--dry-run"]), 0)
                self.assertIn("未执行验证", output.getvalue())
                self.assertNotIn("全部通过", output.getvalue())

    def test_server_includes_migration_check(self):
        commands = [step[1] for step in verify.build_steps("server")]
        self.assertIn(["uv", "run", "alembic", "check"], commands)

    def test_subprocess_launch_failure_returns_nonzero(self):
        with mock.patch.object(verify, "command_available", return_value=True), mock.patch.object(
                verify.subprocess, "run", side_effect=OSError("launch failed")), contextlib.redirect_stdout(io.StringIO()):
            self.assertNotEqual(verify.run_command("test", ["missing"], "web"), 0)

    def test_child_failure_exit_code_preserved(self):
        with mock.patch.object(verify, "command_available", return_value=True), mock.patch.object(
                verify.subprocess, "run", return_value=subprocess.CompletedProcess([], 7)), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(verify.run_command("test", ["missing"], "web"), 7)

    def test_keep_going_runs_later_steps_and_still_fails(self):
        with mock.patch.object(verify, "check_prerequisites"), mock.patch.object(
                verify, "run_command", side_effect=[1, 0, 0, 0]) as run, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(verify.main(["server", "--keep-going"]), 1)
            self.assertEqual(run.call_count, 4)

    def test_default_stops_on_first_failure(self):
        with mock.patch.object(verify, "check_prerequisites"), mock.patch.object(
                verify, "run_command", return_value=1) as run, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(verify.main(["server"]), 1)
            self.assertEqual(run.call_count, 1)


class MarkdownRegressionTests(unittest.TestCase):
    def test_inline_code_remains_in_heading_anchor(self):
        self.assertIn("运行-pytest", common.anchors("## 运行 `pytest`\n"))

    def test_explicit_heading_suffix_does_not_collide(self):
        self.assertEqual(len(common.anchors("## x\n## x-1\n## x\n")), 3)

    def test_angle_link_with_spaces_is_checked(self):
        self.assertEqual(list(common.iter_links("[方案](<设计/a b.md#章节>)\n"))[0][1], "设计/a b.md#章节")


if __name__ == "__main__":
    unittest.main()
