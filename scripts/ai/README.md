# AI 控制层脚本

更新：2026-11-19。仅使用 Python 3.9+ 标准库，不访问网络，幂等可重复执行。

## 入口

```text
python scripts/ai/cli.py docs                  # 文件 + 计划/日志 + 链接
python scripts/ai/cli.py files                 # F-01..F-06
python scripts/ai/cli.py links                 # DOC-05 链接与锚点
python scripts/ai/cli.py verify server         # Ruff + pytest + build
python scripts/ai/cli.py verify web            # 前端构建；--e2e 追加 Playwright
python scripts/ai/cli.py verify android        # Android JVM 单测
python scripts/ai/cli.py verify all            # docs + server + web 构建
python scripts/ai/cli.py new-plan --stage M9 --title "..."
python scripts/ai/cli.py log-entry --id M9-A --title "..."
python scripts/ai/cli.py plan-index --write   # 从计划元数据重建索引
python scripts/ai/cli.py test                  # 脚本自测
```

Windows 可写 `scripts/ai.ps1 docs`；macOS/Linux 可写 `scripts/ai.sh docs`。GitHub Actions 的 `docs` 工作流在 push/PR 上运行 `test` 与 `docs`。

## 规则来源

- [AI 控制层规范](../../doc/规范/AI控制层规范.md)：`AI-*`、`DOC-*`、`CODE-*`、`TEST-*`。
- [代码与文件规范](../../doc/规范/代码与文件规范.md)：`F-01`—`F-10`。
- 计划/日志模板：`doc/规范/模板/`。

## 设计约定

1. 检查失败输出规则编号和可操作建议，退出码非 0。
2. 文档检查不依赖 Git 也能运行；能用 Git 索引时优先检查已跟踪文件。
3. `verify` 不自动启动数据库、Docker 或前端服务；缺少依赖时明确失败，不用“跳过”冒充通过。
4. 脚本不写仓库外路径，不修改业务代码；`new-plan`/`log-entry` 只追加或创建新内容，不覆盖已有文件。
5. 新增检查必须配 `tests/test_ai_tools.py` 用例，并更新规范中的规则表。
