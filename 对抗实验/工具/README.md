# 本地实验与材料校验工具

以下入口只访问固定版本的本地副本，不配置真实模型或访问 Gitee 产品服务。日期目录已含本轮证据，采集器拒绝覆盖；重复运行用新目录。

| 文件 | 用法与边界 |
| --- | --- |
| verify_evidence.py | `python 对抗实验/工具/verify_evidence.py`；只读检查本轮 16 项证据、固定源码 605 项及恢复的 5 张旧图，不重新运行产品 |
| run_local_review.py | `--help`；prepare 建新库，probe 实际 HTTP 与 worker，regression 重跑 unittest；必须 Python 3.12/锁依赖、固定 V-001 且 tracked 干净 |
| start_local_demo.ps1 | 启动 fixture 服务，仅回环 8766；默认本轮新数据库，也可指定 RuntimeName |
| capture_browser.cjs | Node + Playwright，参数为回环 URL、八位日期；使用对应日期的已准备实例及 HTTP normal-flow.json，采集 headless Edge 页面/下载及三视口 |

示例顺序：先在 `.tmp` 内 clone 固定版本并按归档 README 安装独立环境，prepare → 在另一终端启动服务 → probe → capture_browser；regression 使用另一数据目录。`ITIME_PLAYWRIGHT_MODULE` 可设为本机 Playwright 模块路径，否则按普通 Node 模块加载。密码仅从本地 `.runtime` 的演示凭据文件读取，不输出或提交。

本轮使用运行名 itime-review-20261216；源码副本、依赖、环境及限制见[主报告](../验证报告/20261216本地复测与材料恢复报告.md)。脚本的 V-001 固定校验是为了防止混淆基线；收到 V-002 后须按新接口契约另建复测脚本/适配并显式绑定后版，不直接解除检查再称为同一版本结果。

边界合成数据是显式植入，不能当作正常检测结果或吞吐量；fixture 对照不能证明真实大模型安全。退出码与报告中的反例状态分开：probe 会记录 F-01 的三次 FAIL，成功生成报告并不表示所有断言通过。regression 返回 unittest 实际成功与否。

## 2026-12-27 修复后状态更新

新增 retest_fixed_export.py（setup/regression/probe）与 retest_fixed_browser.cjs 对 V-002 进行本地有限功能验证；默认路径和日期固定本轮，重复运行前改用新目录，避免覆盖既有证据。

详见[修复版复测报告](../验证报告/20261227修复版独立复测报告.md)。
