# AI 控制层脚本

更新：2026-11-25。脚本自身仅使用 Python 3.9+ 标准库；文档检查不访问网络。`verify` 委托的包管理、构建和业务测试可能访问网络或隔离数据库。

## 入口

```text
python scripts/ai/cli.py docs                  # 文件 + 计划/日志 + 链接
python scripts/ai/cli.py files                 # F-01..F-06
python scripts/ai/cli.py links                 # DOC-05 链接与锚点
python scripts/ai/cli.py verify server         # Ruff + pytest + alembic check + build
python scripts/ai/cli.py verify web            # 前端构建；--e2e 追加 Playwright
python scripts/ai/cli.py verify android        # Android JVM 单测
python scripts/ai/cli.py verify all            # docs + server + web 构建
python scripts/ai/cli.py new-plan --stage M9 --title "..."
python scripts/ai/cli.py log-entry --id M9-A --title "..."
python scripts/ai/cli.py plan-index --write   # 从计划元数据重建索引
python scripts/ai/cli.py test                  # 脚本自测
```

Windows 可写 `scripts/ai.ps1 docs`；macOS/Linux 可写 `scripts/ai.sh docs`。GitHub Actions 的 `docs` 工作流在 push/PR 上以 Windows/Linux、Python 3.9/3.13 矩阵运行 `test` 与 `docs`。

## 规则来源

- [AI 控制层规范](../../doc/规范/AI控制层规范.md)：`AI-*`、`DOC-*`、`CODE-*`、`TEST-*`。
- [代码与文件规范](../../doc/规范/代码与文件规范.md)：`F-01`—`F-10`。
- 计划/日志模板：`doc/规范/模板/`。

## 设计约定

1. 检查失败输出规则编号和可操作建议，退出码非 0。
2. 文档检查不依赖 Git 也能运行；能用 Git 时检查已跟踪文件与未被忽略的新文件，避免漏掉未暂存的交付文件。
3. `verify` 不自动启动数据库、Docker 或前端服务；缺少依赖时明确失败，不用“跳过”冒充通过。
4. `new-plan`/`log-entry` 不写仓库外路径；计划主题和日志目标仅接受文件名，拒绝越界和目录外符号链接。新计划独占创建，索引由同一生成器刷新；重复计划或日志编号直接失败。不要并发修改同一计划索引或日志文件。
5. `--body-file` 只接受仓库内相对路径的 `.md`/`.txt`，拒绝隐藏配置目录；草稿可放在忽略的 `.tmp/`。日志编号重复时即使标题不同也拒绝追加。
6. `log-entry` 生成带 `ai-log:v1` 和 `ai-log:draft` 标记的草稿。填写真实版本、环境、命令/结果、证据和边界后，移除 `ai-log:draft`，保留版本标记。未填写草稿不能通过门禁；历史日志保留原貌，不强制套新模板。
7. `docs` 同时检查索引与元数据是否一致；已完成计划须链接到验收目录中真实日志的现存章节，不能仅指向整个文件或验收清单。
8. `verify --dry-run` 仅预览，返回 0 表示命令预览成功，汇总明确写“未执行验证”。它不证明依赖、构建或测试通过。
9. 新增检查必须配 `tests/` 中的回归用例，并更新规范中的规则表。脚本可检查格式和路径；日志真实性、产品范围和档案只读仍需人工对照差异与证据。
