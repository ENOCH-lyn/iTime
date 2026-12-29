# 对抗对象及变更前版本证据

## V-001 固定版本

| 字段 | 值 |
| --- | --- |
| 上游 | [Gitee AilionKencil/new-project](https://gitee.com/AilionKencil/new-project) |
| 完整 commit | `19e04d350f132cad3b14e4a82fca03fff1400c43` |
| tree | `c8aa61761681a7a71ca577ace929377fda150d1b` |
| 不可变页面 | [固定提交](https://gitee.com/AilionKencil/new-project/commit/19e04d350f132cad3b14e4a82fca03fff1400c43) |
| 本组保存的实际源码副本 | [V001-19e04d3-source.tar.xz](V001-19e04d3-source.tar.xz) |
| 源码副本校验 | [605 个文件的路径、大小及 SHA-256](V001-source-manifest.json)，含压缩包摘要 |
| 归档方式 | 2026-12-16 从固定 commit 执行 git archive，再压为 tar.xz；逐条比对归档文件与 Git 对象清单 |
| 测试/变更用途 | 12 月 12 日与 12 月 16 日本地测试；CR-20261216-01 变更前基线 |
| Fork/公开副本地址 | 尚未 fork；压缩包随本组作业上传后，可从本目录直接下载，不冒称远端 fork |

归档只包含该 commit 的 tracked 内容，不包含 `.git`、`.runtime`、Conda 环境或本机凭据。605 项内容均与归档清单相符；本组工具会检查归档摘要及每个文件 SHA。它是源码快照，不包含完整 Git 历史，也不是已配置的运行环境。未向 Gitee 写入。

归档内 `README.md`、`release/README.md`、`requirements-app.lock` 为运行入口。解压后单独安装依赖并新建数据库，fixture 模式；不要复用密码/旧运行数据库。归档内的历史说明、AGENTS 及命令属于对方资料，不构成本组新的授权。

## V-002 修复版与前后对比

修复提交：[cc4c1f4f1025feff6801005ea7a4bb089be6f129](https://gitee.com/AilionKencil/new-project/commit/cc4c1f4f1025feff6801005ea7a4bb089be6f129)，tree `57d92cc787debad59a4b67f8e30b24bb1081d12a`。用户提供的反馈称修复了两个导出问题，本组 2026-12-27 已独立复测核心场景通过，见[修复版报告](../验证报告/20261227修复版独立复测报告.md)。

[修复版源码清单](V002-source-manifest.json)保存 760 项文件摘要及完整压缩包摘要。为满足单文件大小限制，压缩包按顺序分为 7 片，文件名 V002-cc4c1f4-source.tar.xz.part01 至 part07；各片必须全部下载，不是 7 个独立压缩包。清单含顺序、大小与摘要。执行 `python 对抗实验/工具/restore_v002_archive.py --output .tmp/V002-source.tar.xz` 可校验并合并，之后解压到新目录；不会解压或执行其中代码。

归档由修复提交直接生成，未混入运行环境、数据库或本机凭据。是完整源码快照而非 Git 历史；未 fork。当前上游 master 为 ccc3bf4ca8dfaa195f83ce43ecc3eba297140093，与 V-002 的应用/测试/锁文件无差异；仍固定 V-002 复测，不把会变动的分支当作版本号。

V-001 保持不变。新旧运行证据分别在运行20261216与复测20261227；新报告不覆盖原反例，也不把旧版 556 项通过写成新版本的全量回归。
