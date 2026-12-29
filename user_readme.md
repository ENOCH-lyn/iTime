# iTime 个性化学习推荐使用说明

本说明介绍 iTime 网页端的“个性化学习推荐”。功能按五个页面组织，用户日常只需填写课程目标、上传资料、描述当前需要，并查看系统给出的建议。

## 打开功能

登录 iTime 后，点击导航栏的“个性化学习推荐”。页面内有五个中文入口：

| 页面 | 作用 |
|---|---|
| 首页 | 查看课程、创建课程、继续上次学习 |
| 课程学习 | 输入本次问题、可用时间和精力，生成下一步建议并开始计时 |
| 学习日志 | 记下进度、困难和下次计划 |
| 项目计划 | 生成或手动编排任务与交付物 |
| 资料与记录 | 上传课程材料，查看反馈与来源依据，导出课程记录 |

## 第一次使用

### 1. 创建课程

在“首页”点“添加课程”，填写课程名称、学科和当前目标。目标可以直接用日常语言描述，例如“六级写作能在规定时间内写完，并减少语法错误”。“我的情况”可以写当前困难，也可以留空。

保存后会进入这门课的“课程学习”页面。

### 2. 上传自己的材料

进入“资料与记录”，在上传框选择讲义、练习、答案解析或个人记录。支持 PDF、DOCX、TXT、MD、CSV 和常见图片格式。每份文件最多 10 MB，系统使用提取出的前 12000 个字符。图片会经过文字提取处理，手写或复杂版式的识别结果需要自己检查。原始文件请自行保留。

不用预先填写英文学科代码、题型代码或数据库信息。把材料放进对应课程即可。

### 3. 生成一条建议

进入“课程学习”，选择课程后填写：

- **现在有多少时间**：选择这次能投入的时间。
- **当前精力**：选择比较累、一般或充足。
- **这次想解决的问题**：可选填写，例如“匹配题定位太慢”。留空时按课程目标推荐。

点击“推荐下一步”。结果会直接显示建议内容、理由、操作步骤、完成标准和预计时间。展开“查看推荐依据与原文”，确认引用确实来自上传材料。

### 4. 计时并留下反馈

确认建议适合自己后，点“开始学习”。可以暂停、继续或结束 iTime 专注计时。结束后选择“已完成”“完成一部分”或“卡住了”，可以再写一句成果或困难。之后的课程建议会参考这些记录。

## 五个页面

### 首页

课程卡片显示课程目标、资料数量和学习反馈次数。点“继续学习”会打开对应课程。点“查看资料与记录”可直接进入该课程的材料和历史反馈。

### 课程学习

这个页面只负责“现在做什么”。根据当下时间和精力生成一条建议，再直接开始计时。建议不是自动写入 iTime 任务或日历，用户确认后才开始专注。

### 学习日志

“首页 → 从课表添加”可勾选已确认的课表课程。同名同教师的时段可以合并，也可分开建课或选已有课程。解除关联保留记录。点击“记录进度”，只写学到哪里即可保存，时间默认为本机当前时间，也能补记。上课和个人学习分开汇总，最近自评掌握单独显示。日志可筛选、编辑、删除、导出 Markdown 或 CSV。直接保存无需模型。使用 AI 整理时，先核对进度与时长再保存。推荐反馈自动生成一条可编辑的日志，原始计时、反馈独立保留。

### 项目计划

输入项目要求，可选课程、检索资料或上传文件。每份文件使用一个相关摘录。手动创建或通过全局对话模型生成计划，核对引用、任务和依赖后确认，按需转为待办。手动修改后请保存草稿或重新确认。生成与整理会消耗 AI 额度，使用的材料与回复会保留在对话中。项目可导出 JSON。

### 资料与记录

这里可以增加或移除课程资料、修改课程目标、查看完成/部分完成/卡住次数及每次留下的反馈，并导出课程和学习证据 JSON。导出的 JSON 包含提取文本和记录，不包含原始上传文件。

## 结果依据与当前范围

- 课程建议来自该课程的材料和近期反馈，页面显示引用摘录供核对。
- 推荐使用关键词检索和 iTime 管理员配置的 AI 服务。调用会按 iTime 的现有 AI 额度计费。
- 目前每次生成一条建议，不会自动规划整学期日历，也不会自动创建任务。
- 这是 iTime Web 功能。原生 Android 尚未加入此入口。
- 当前没有集成 Pxplore 论文中的训练后 SFT/GRPO 策略权重，也没有完整实现论文的强化学习优化和画像状态推断。
- 个人画像摘要主要来自用户填写和实际反馈统计，不应把模型猜测当成已验证的能力结论。

## 项目入口

- [iTime 项目说明](README.md)
- [功能设计与技术边界](doc/设计/iTime-个性化学习推荐.md)
- [服务端实现](server/src/itime/learning/)
- [浏览器流程验证](web/e2e/learning.spec.ts)

---

## iTime 项目结构与文件手册

更新于 2026-12-28。上半部分介绍学习推荐的操作方法，以下按实际工作区解释项目如何构建、请求经过哪些模块、各个文件负责什么。

### 目录速查

| 跳转 | 起点 | 文件数 |
| --- | --- | ---: |
| [根目录与构建入口](#根目录与构建入口) | `iTime/ 与 .github/` | 21 |
| [服务端与数据库](#服务端与数据库) | `server/` | 431 |
| [网页端与管理后台](#网页端与管理后台) | `web/` | 176 |
| [原生安卓客户端](#原生安卓客户端) | `android/` | 115 |
| [开发与本机工具](#开发与本机工具) | `scripts/` | 18 |
| [项目文档](#项目文档) | `doc/` | 110 |
| [课程材料归档](#课程材料归档) | `对抗实验/` | 79 |
| **合计** | **工作区项目文件** | **950** |

按 Git 跟踪文件和未被忽略的新增文件去重统计，包含尚未提交的改动。一个归档、图片或分卷各计一个文件。第三方依赖、缓存、本地配置和运行产物只在[本机生成目录](#本机生成目录)解释用途。文件存在不代表已部署或通过测试。

### 项目总览

```text
iTime/
├─ server/                      # FastAPI、后台进程、数据与测试
│  ├─ src/itime/                # 应用入口和各业务包
│  │  └─ migrations/versions/   # Alembic 版本脚本
│  ├─ performance/              # 性能场景与报告
│  ├─ recovery/                 # 恢复演练
│  ├─ scripts/                  # 服务端初始化工具
│  └─ tests/                    # pytest 服务端验证
├─ web/                         # Vue 用户端与管理后台
│  ├─ src/                      # pages、components、lib、shell
│  ├─ public/                   # 静态资源
│  └─ e2e/                      # Playwright 浏览器测试
├─ android/
│  ├─ app/src/main/java/com/itime/app/
│  │  ├─ data/repository/       # 账号、任务、日历、导入和 AI
│  │  ├─ domain/                # 日期、学期、节次与同步规则
│  │  └─ ui/                    # Compose 屏幕与导航
│  ├─ app/schemas/              # Room 本地数据库结构
│  └─ gradle/                   # 依赖版本和构建启动器
├─ scripts/                     # 本机服务与工程工具
├─ doc/                         # 需求、设计、计划和验证
├─ .github/workflows/           # 自动检查
├─ 对抗实验/                    # 独立课程材料
├─ compose.yaml                 # PostgreSQL 与 Mailpit
└─ .env.example                 # 本地环境变量示例
```

### 从功能定位代码

下表的网页路径从 `web/src/` 开始，服务端路径从 `server/src/itime/` 开始。点击文件名可打开对应源码。查找某个具体文件时，可用 Ctrl+F 搜索完整文件名。

| 功能 | 网页入口 | 服务端关键文件 | 验证入口 |
| --- | --- | --- | --- |
| 注册与登录 | [AuthPage.vue](web/src/pages/AuthPage.vue) | [auth/router.py](server/src/itime/auth/router.py) | [auth.spec.ts](web/e2e/auth.spec.ts) |
| 任务与项目 | [TaskWorkspacePage.vue](web/src/pages/TaskWorkspacePage.vue) | [tasks/service.py](server/src/itime/tasks/service.py) | [test_tasks.py](server/tests/test_tasks.py) |
| 课表截图导入 | [CalendarImportDialog.vue](web/src/components/CalendarImportDialog.vue) | [calendar/screenshot_service.py](server/src/itime/calendar/screenshot_service.py) | [test_calendar_screenshot_imports.py](server/tests/test_calendar_screenshot_imports.py) |
| AI 对话与提案 | [AIPage.vue](web/src/pages/AIPage.vue) | [ai/agent_runtime.py](server/src/itime/ai/agent_runtime.py) | [ai-conversations.spec.ts](web/e2e/ai-conversations.spec.ts) |
| 推荐与计时 | [LearningPage.vue](web/src/pages/LearningPage.vue) | [learning/router.py](server/src/itime/learning/router.py) | [learning.spec.ts](web/e2e/learning.spec.ts) |
| 课表关联与学习日志 | [LearningJournal.vue](web/src/components/LearningJournal.vue) | [learning/journal.py](server/src/itime/learning/journal.py) | [test_learning.py](server/tests/test_learning.py) |
| 学习项目与依赖 | [StudyPlanner.vue](web/src/components/StudyPlanner.vue) | [project_planner/plan.py](server/src/itime/project_planner/plan.py) | [learning.spec.ts](web/e2e/learning.spec.ts) |
| 后台额度管理 | [AdminQuotaManagement.vue](web/src/components/AdminQuotaManagement.vue) | [quota/admin_router.py](server/src/itime/quota/admin_router.py) | [quota.spec.ts](web/e2e/quota.spec.ts) |

### 各端怎样构建

| 位置         | 依赖与构建过程                                                                                              | 运行结果                                                                    |
| ---------- | ---------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------- |
| 根目录        | 开发用 `compose.yaml` 提供 PostgreSQL 和邮件测试服务 Mailpit。部署编排另见 `compose.prod.yaml`                          | 开发时还要启动 API、前端和所需后台进程                                                   |
| `server/`  | Python 3.13，uv 根据 `pyproject.toml` 和 `uv.lock` 准备依赖。Alembic 从 `src/itime/migrations/` 读取版本           | Uvicorn 调用 `itime.main:create_app` 创建 FastAPI 应用。邮件、AI 作业、订阅和清理等由独立进程处理 |
| `web/`     | Node.js 24、pnpm 11。执行 `pnpm build` 时先由 vue-tsc 检查类型，再由 Vite 打包                                       | 静态站点输出到 `web/dist/`，部署镜像使用 Nginx 提供页面并转发 API                            |
| `android/` | Gradle Wrapper 读取版本目录和 app 配置，编译 Kotlin、Compose 和资源。Windows 调试构建入口为 `gradlew.bat :app:assembleDebug` | APK 位于 `app/build/outputs/apk/`。普通版与家庭版由构建参数选择，家庭版还依赖本机资源               |

**一次任务编辑如何跨端同步**

网页由任务工作区调用 `lib/tasks.ts`，经 `lib/api.ts` 访问任务接口。服务端路由把请求交给任务业务层，数据库保存变更。Android 由 `data/repository/TaskRepository.kt` 访问本地数据，离线写入先进入待传队列，`data/sync/SyncEngine.kt` 负责联网同步。Room 的 `1.json` 描述手机本地表结构，服务端 PostgreSQL 的演进由 Alembic 迁移文件记录。

**怎样读文件树**

每个代码块首行是相对于仓库的路径。带斜杠的条目是目录，末端文件右侧是用途。服务端各业务包分开列出，同名的 `router.py`、`models.py` 和 `service.py` 分别对应所在业务的接口、持久化模型与业务逻辑。

### 根目录与构建入口

[返回目录速查](#目录速查)


```text
iTime/
├─ .github/
│  └─ workflows/
│     └─ docs.yml  # 持续集成中的文档检查流程
├─ .editorconfig  # 编辑器缩进、编码和换行约定
├─ .env.example  # 本地配置示例，供创建 .env.local
├─ .env.prod.example  # 容器部署环境变量模板
├─ .gitignore  # 排除本机配置、依赖与构建产物
├─ .uicraft.md  # 界面设计约定
├─ 01 一键启动 iTime.cmd  # 启动本机服务
├─ 02 停止 iTime.cmd  # 停止本机服务
├─ 03 打开管理后台.cmd  # 打开管理员界面
├─ 04 查看手机连接地址.cmd  # 查看手机接入本机的地址
├─ 05 使用说明.html  # 本机版图文使用说明
├─ AGENTS.md  # 协作约束、文档职责与检查入口
├─ LICENSE  # 项目许可条款
├─ README.md  # 产品概览、开发环境与测试入口
├─ cloud.md  # 云端部署与运维边界
├─ compose.performance.yaml  # 交互、布局与视觉规范
├─ compose.prod.yaml  # 固定资源性能验证环境
├─ compose.recovery.yaml  # 数据库、API、Web 与后台进程部署编排
├─ compose.yaml  # 隔离源库与恢复库的演练环境
├─ designer.md  # 开发用 PostgreSQL 与 Mailpit
└─ user_readme.md  # 学习推荐使用说明与本文件结构手册
```

### 服务端与数据库

[返回目录速查](#目录速查)

[应用入口](server/src/itime/main.py) · [数据库变更](#数据库版本) · [服务端测试](#服务端测试)

#### 运行配置与辅助程序

```text
server/
├─ performance/
│  ├─ __init__.py  # 性能工具包入口
│  ├─ ai_isolation.py  # 隔离 AI 工作负载
│  ├─ contracts.py  # 定义性能场景与指标约定
│  ├─ locustfile.py  # Locust 并发用户行为
│  ├─ maintenance.py  # 维护任务负载
│  ├─ queues.py  # 队列积压与处理场景
│  ├─ report.py  # 汇总性能结果
│  ├─ run.py  # 编排性能基线运行
│  ├─ safety.py  # 约束性能环境与测试目标
│  ├─ sampler.py  # 采样资源和运行指标
│  ├─ saturation.py  # 饱和与容量边界场景
│  ├─ seed.py  # 组织基线数据生成
│  ├─ seed_core.py  # 生成核心业务数据
│  ├─ seed_history.py  # 生成历史记录负载
│  ├─ seed_verify.py  # 检查基线数据完整性
│  ├─ synthetic_workers.py  # 模拟后台作业处理
│  └─ upstream.py  # 模拟外部服务响应
├─ recovery/
│  ├─ __init__.py  # 恢复演练包入口
│  ├─ contracts.py  # 演练数据与状态约定
│  ├─ finalize.py  # 恢复收尾处理
│  ├─ ledger.py  # 记录恢复所需台账
│  ├─ pgbackrest.py  # 封装 pgBackRest 操作
│  ├─ replay.py  # 重放恢复台账
│  ├─ report.py  # 汇总恢复报告
│  ├─ run.py  # 协调恢复演练流程
│  ├─ safety.py  # 检查演练环境边界
│  └─ verify.py  # 核对恢复后的数据
├─ scripts/
│  ├─ bootstrap_admin.py  # 初始化管理员账号
│  └─ download-vosk-model.ps1  # 准备本地语音识别模型
├─ .dockerignore  # 容器构建上下文排除项
├─ .python-version  # 开发 Python 版本标记
├─ Dockerfile.performance  # 性能环境服务镜像
├─ Dockerfile.prod  # 部署用 Python 服务镜像
├─ Dockerfile.recovery-postgres  # 恢复演练 PostgreSQL 镜像
├─ alembic.ini  # Alembic 配置及脚本位置
├─ pyproject.toml  # Python 版本、依赖、打包与测试配置
└─ uv.lock  # uv 的精确依赖锁定记录
```

#### 应用装配与业务模块

源代码根目录为 `server/src/`，Python 包名为 `itime`。以下先列包根文件，再按业务目录展开。

```text
server/src/itime/
├─ __init__.py  # iTime Python 包入口
├─ config.py  # 读取、校验运行配置
├─ database.py  # 数据库引擎、连接及会话管理
├─ errors.py  # 统一业务异常与错误响应
├─ mail_worker.py  # 异步领取并发送邮件
├─ main.py  # create_app 创建 FastAPI 应用并装配路由
├─ middleware.py  # 请求处理链与通用中间件
├─ observability.py  # 请求日志与运行观测
└─ schemas.py  # 跨业务共用的数据结构
```

#### 账号注销 · account_deletion

```text
server/src/itime/account_deletion/
├─ __init__.py  # Python 包入口
├─ models.py  # 注销申请与状态表
├─ quiesce.py  # 停止注销账号的在途处理
├─ router.py  # 申请、撤销等接口
├─ schemas.py  # 注销请求和响应
├─ service.py  # 注销状态流转
└─ worker.py  # 撤销期届满后清理账号
```

#### 管理后台 · admin

```text
server/src/itime/admin/
├─ __init__.py  # Python 包入口
├─ cli.py  # 管理命令行
├─ management.py  # 用户与注册策略管理
├─ models.py  # 管理员与认证数据表
├─ operations.py  # 管理操作处理
├─ router.py  # 后台认证和管理接口
└─ security.py  # 管理员身份与二次验证
```

#### AI 配置、会话与作业 · ai

```text
server/src/itime/ai/
├─ assets/
│  └─ transcription_probe.wav  # 检测语音转写能力的 WAV 样本
├─ tools/
│  ├─ __init__.py  # Python 包入口
│  ├─ readonly.py  # 只读工具处理函数
│  ├─ registry.py  # 注册工具并分派调用
│  ├─ schemas.py  # 工具参数校验
│  └─ write_previews.py  # 构建写操作预览，等待确认
├─ __init__.py  # Python 包入口
├─ action_proposals.py  # 构建待确认的业务写入提案
├─ admin_cost_router.py  # 后台成本接口
├─ admin_governance_router.py  # 后台日志与质检接口
├─ admin_router.py  # 后台模型配置接口
├─ agent_models.py  # Agent 运行记录
├─ agent_proposal_service.py  # 处理 Agent 提案
├─ agent_router.py  # Agent 对话运行接口
├─ agent_runtime.py  # 调度模型、工具与审批中断
├─ audio_validation.py  # 校验音频输入
├─ conversation_models.py  # 会话和消息表
├─ conversation_provider.py  # 适配对话模型调用
├─ conversation_router.py  # 会话、消息与流式接口
├─ conversation_schemas.py  # 会话输入输出约定
├─ conversation_service.py  # 管理消息、上下文与会话状态
├─ cost_service.py  # 统计供应商调用成本
├─ document_router.py  # 文档附件接口
├─ document_service.py  # 提取附件正文
├─ governance_models.py  # 日志与质检数据表
├─ governance_schemas.py  # 治理接口数据结构
├─ governance_service.py  # 管理日志、质检与隐私规则
├─ image_router.py  # 图片附件接口
├─ image_validation.py  # 检查图片内容和格式
├─ job_router.py  # 异步作业接口
├─ job_service.py  # 作业提交与状态管理
├─ models.py  # AI 配置、作业与媒体数据表
├─ pricing.py  # 模型计价计算
├─ privacy_router.py  # 用户隐私偏好接口
├─ provider.py  # 模型供应商适配层
├─ relevance.py  # 上下文相关性判断
├─ retention_worker.py  # 清理过期正文日志与质检样本
├─ routing_service.py  # 主备模型路由选择
├─ schemas.py  # AI 公共请求和响应
├─ screenshot_provider.py  # 截图识别服务适配
├─ tool_proposal_router.py  # 工具提案确认与处理接口
├─ transcription_provider.py  # 转写供应商适配
├─ transcription_router.py  # 语音转写接口
├─ transcription_schemas.py  # 转写请求和响应
├─ transcription_service.py  # 转写作业与结果处理
├─ usage.py  # 模型用量记录和换算
├─ voice_router.py  # 语音输入接口
├─ voice_service.py  # 短语音本地识别
└─ worker.py  # 领取并执行持久化 AI 作业
```

#### 账号认证 · auth

```text
server/src/itime/auth/
├─ __init__.py  # Python 包入口
├─ mail.py  # 验证与重置邮件
├─ models.py  # 账号、凭证与会话表
├─ router.py  # 注册、登录和账号接口
├─ security.py  # 密码与认证校验
└─ session.py  # 会话创建、查找与撤销
```

#### 日历课表 · calendar

```text
server/src/itime/calendar/
├─ __init__.py  # Python 包入口
├─ addition_service.py  # 追加单次日程
├─ ai_import_enqueue.py  # 提交 AI 导入作业
├─ ai_import_provider.py  # 识别课表来源并生成候选
├─ ai_import_router.py  # AI 导入接口
├─ cleanup_worker.py  # 清理到期日历回收项
├─ exception_service.py  # 单次变更与例外处理
├─ import_fetcher.py  # 读取导入来源
├─ import_parsers.py  # 解析课表文件与文本
├─ import_router.py  # 导入批次与候选确认接口
├─ import_schemas.py  # 导入数据结构
├─ import_service.py  # 组织候选、校对及写入
├─ lifecycle_service.py  # 删除、恢复与生命周期管理
├─ models.py  # 课表、学期与事件表
├─ ocr_service.py  # 截图本地 OCR 后备识别
├─ recurrence.py  # 展开重复规则
├─ router.py  # 日历、学期与系列接口
├─ schemas.py  # 日历请求和响应
├─ screenshot_router.py  # 截图导入接口
├─ screenshot_schemas.py  # 截图候选数据结构
├─ screenshot_service.py  # 将识别结果转换为排课候选
├─ series_service.py  # 管理重复日程系列
├─ service.py  # 日历公共业务逻辑
├─ subscription_exception_service.py  # 订阅日程单次例外
├─ subscription_fetcher.py  # 获取 ICS 订阅内容
├─ subscription_parser.py  # 解析订阅日历
├─ subscription_projection.py  # 将订阅项映射为日历展示数据
├─ subscription_router.py  # 订阅管理接口
├─ subscription_schemas.py  # 订阅请求与响应
├─ subscription_service.py  # 订阅更新与状态管理
├─ subscription_worker.py  # 异步刷新订阅
└─ time_math.py  # 日期、周次与时间计算
```

#### 个人数据导出 · data_export

```text
server/src/itime/data_export/
├─ __init__.py  # Python 包入口
├─ archive.py  # 生成导出归档
├─ models.py  # 导出任务表
├─ router.py  # 提交导出与下载接口
├─ schemas.py  # 导出参数和状态
├─ service.py  # 管理导出任务
├─ snapshot.py  # 采集用户数据快照
└─ worker.py  # 异步执行导出
```

#### 专注与困难记录 · execution

```text
server/src/itime/execution/
├─ __init__.py  # Python 包入口
├─ cleanup_worker.py  # 清理过期困难记录
├─ difficulty_service.py  # 记录和修订困难
├─ models.py  # 专注与困难数据表
├─ router.py  # 专注状态、补记及困难接口
├─ schemas.py  # 执行数据结构
├─ service.py  # 专注会话状态及进度
└─ time_math.py  # 计算专注时间区间
```

#### 学习课程与推荐 · learning

```text
server/src/itime/learning/
├─ __init__.py  # Python 包入口
├─ engine.py  # 加载内置学习内核
├─ journal.py  # 关联课表并增删改查学习日志
├─ learning_kernel.py  # 检索课程材料、组织依据与推荐输入
├─ models.py  # 课程、推荐与学习记录表
├─ router.py  # 课程、资料、推荐、计时与反馈接口
├─ schemas.py  # 学习请求与响应
└─ service.py  # 协调学习推荐和反馈流程
```

#### 数据库版本

文件名前缀表示版本标识，具体依赖以各脚本的 `down_revision` 为准。0061 引入学习推荐，0062 增补课程关联、日志与学习项目。

```text
server/src/itime/migrations/
├─ versions/
│  ├─ 0001_foundation.py  # 迁移 · 基础表
│  ├─ 0002_accounts_email_accounts_and_revocable_sessions.py  # 迁移 · 账号、邮箱和可撤销会话
│  ├─ 0003_admin_authentication.py  # 迁移 · 管理员认证
│  ├─ 0004_registration_and_user_management.py  # 迁移 · 注册及用户管理
│  ├─ 0005_tasks_and_projects.py  # 迁移 · 任务与项目
│  ├─ 0006_time_settings_terms.py  # 迁移 · 时间设置和学期
│  ├─ 0007_calendar_series.py  # 迁移 · 日历系列
│  ├─ 0008_calendar_exceptions.py  # 迁移 · 单次例外
│  ├─ 0009_task_schedules.py  # 迁移 · 任务排程
│  ├─ 0010_calendar_additions.py  # 迁移 · 追加日程
│  ├─ 0011_calendar_file_imports.py  # 迁移 · 文件导入
│  ├─ 0012_ai_config_versions.py  # 迁移 · AI 配置版本
│  ├─ 0013_ai_jobs_media.py  # 迁移 · 作业与媒体
│  ├─ 0014_calendar_screenshot_imports.py  # 迁移 · 截图导入
│  ├─ 0015_calendar_subscriptions.py  # 迁移 · 日历订阅
│  ├─ 0016_task_lifecycle.py  # 迁移 · 任务生命周期
│  ├─ 0017_ai_conversations.py  # 迁移 · AI 会话
│  ├─ 0018_ai_governance.py  # 迁移 · 日志与质检
│  ├─ 0019_ai_provider_costs.py  # 迁移 · 供应商成本
│  ├─ 0020_ai_provider_cost_lifecycle.py  # 迁移 · 成本记录生命周期
│  ├─ 0021_ai_user_quota.py  # 迁移 · 用户额度
│  ├─ 0022_ai_proposals_planning.py  # 迁移 · 提案和规划
│  ├─ 0023_planning_integration.py  # 迁移 · 规划集成
│  ├─ 0024_planning_lifecycle.py  # 迁移 · 计划生命周期
│  ├─ 0025_execution_difficulties.py  # 迁移 · 执行与困难
│  ├─ 0026_review_memory.py  # 迁移 · 复盘与记忆
│  ├─ 0027_data_exports.py  # 迁移 · 数据导出
│  ├─ 0028_sync_feed.py  # 迁移 · 同步变更流
│  ├─ 0029_account_deletions.py  # 迁移 · 账号注销
│  ├─ 0030_public_task_links.py  # 迁移 · 任务公开链接
│  ├─ 0031_plan_source_conflicts.py  # 迁移 · 计划来源冲突
│  ├─ 0032_calendar_subscription_exceptions.py  # 迁移 · 订阅单次例外
│  ├─ 0033_ai_fallback_routes.py  # 迁移 · 备用模型路由
│  ├─ 0034_calendar_lifecycle.py  # 迁移 · 日历生命周期
│  ├─ 0035_voice_transcriptions.py  # 迁移 · 语音转写
│  ├─ 0036_transcription_quota_usage.py  # 迁移 · 转写用量与额度
│  ├─ 0037_registration_email_verification.py  # 迁移 · 注册邮箱验证
│  ├─ 0038_agent_task_plan.py  # 迁移 · Agent 任务规划
│  ├─ 0039_calendar_ai_import_sources.py  # 迁移 · AI 导入来源
│  ├─ 0040_calendar_ai_import_jobs.py  # 迁移 · AI 导入作业
│  ├─ 0041_ai_import_source_check.py  # 迁移 · 导入来源检查
│  ├─ 0042_memory_ai_tool.py  # 迁移 · 记忆工具
│  ├─ 0043_ai_action_proposals.py  # 迁移 · AI 操作提案
│  ├─ 0044_ai_action_delete_task.py  # 迁移 · 任务删除提案
│  ├─ 0045_ai_course_delete.py  # 迁移 · 课程删除
│  ├─ 0046_ai_course_update.py  # 迁移 · 课程修改
│  ├─ 0047_ai_occurrence_exception.py  # 迁移 · 单次例外提案
│  ├─ 0048_ai_plan_block_create.py  # 迁移 · 创建计划块
│  ├─ 0049_ai_plan_block_delete.py  # 迁移 · 删除计划块
│  ├─ 0050_ai_course_create.py  # 迁移 · 创建课程
│  ├─ 0051_ai_plan_block_batch.py  # 迁移 · 批量操作计划块
│  ├─ 0052_course_teacher_group.py  # 迁移 · 课程教师及分组
│  ├─ 0053_email_verification_default_off.py  # 迁移 · 默认关闭邮箱验证
│  ├─ 0054_weather_location.py  # 迁移 · 天气位置
│  ├─ 0055_manual_admin_totp.py  # 迁移 · 管理员手动配置二次验证
│  ├─ 0056_term_proposals.py  # 迁移 · 学期提案
│  ├─ 0057_agent_runs.py  # 迁移 · Agent 运行记录
│  ├─ 0058_conversation_reasoning.py  # 迁移 · 会话推理信息
│  ├─ 0059_timetable_courses_tool.py  # 迁移 · 课表课程工具
│  ├─ 0060_occurrence_batch_tool.py  # 迁移 · 单次日程批量工具
│  ├─ 0061_learning.py  # 迁移 · 课程与推荐记录
│  └─ 0062_study.py  # 迁移 · 课表关联、学习日志和项目
├─ env.py  # 配置 Alembic 迁移环境
└─ script.py.mako  # 生成新迁移的 Python 模板
```

#### 受限网络访问 · network

```text
server/src/itime/network/
├─ __init__.py  # Python 包入口
└─ restricted_http.py  # 约束外部 HTTP 请求
```

#### 日周规划 · planning

```text
server/src/itime/planning/
├─ __init__.py  # Python 包入口
├─ job_service.py  # 管理规划异步作业
├─ models.py  # 规划版本、时间块与提案表
├─ plan_service.py  # 日周计划与版本管理
├─ proposal_service.py  # 规划提案确认与应用
├─ provider.py  # 规划模型适配
├─ router.py  # 日周计划 API
├─ schemas.py  # 规划请求与响应
├─ snapshot_service.py  # 汇总规划输入快照
├─ source_conflict_service.py  # 检测来源变化产生的冲突
└─ validation.py  # 校验时间安排和约束
```

#### 学习项目规划 · project_planner

```text
server/src/itime/project_planner/
├─ __init__.py  # Python 包入口
├─ generator.py  # 结合材料生成项目草案
├─ plan.py  # 校验项目依据、任务和依赖图
└─ router.py  # 日志草稿、知识检索及项目接口
```

#### 任务公开链接 · public_links

```text
server/src/itime/public_links/
├─ __init__.py  # Python 包入口
├─ fetcher.py  # 读取公开链接
├─ parser.py  # 提取链接页面内容
├─ router.py  # 公开链接 API
├─ service.py  # 处理任务关联链接
└─ worker.py  # 异步读取公开链接
```

#### AI 金额额度 · quota

```text
server/src/itime/quota/
├─ __init__.py  # Python 包入口
├─ admin_router.py  # 后台额度配置
├─ models.py  # 额度策略与账本表
├─ reconciliation.py  # 释放失效作业的预留额
├─ router.py  # 查询用户可用额度
├─ schemas.py  # 额度请求与响应
└─ service.py  # 预算预留、扣减与释放
```

#### 复盘与长期记忆 · review

```text
server/src/itime/review/
├─ __init__.py  # Python 包入口
├─ cleanup_worker.py  # 清理到期记忆
├─ fact_service.py  # 汇总复盘事实
├─ job_service.py  # 管理复盘生成作业
├─ memory_service.py  # 管理长期记忆
├─ memory_suggestions.py  # 提取记忆候选
├─ models.py  # 复盘、批注和记忆表
├─ personalization.py  # 生成个性化召回线索
├─ provider.py  # 复盘模型适配
├─ router.py  # 复盘、批注和记忆接口
├─ schemas.py  # 复盘请求与响应
└─ service.py  # 复盘流程与版本管理
```

#### 个人统计 · statistics

```text
server/src/itime/statistics/
├─ __init__.py  # Python 包入口
├─ router.py  # 个人统计查询接口
├─ schemas.py  # 统计结果结构
├─ service.py  # 汇总任务、计划与专注指标
└─ time_math.py  # 活动日及时间段分配
```

#### 跨端同步 · sync

```text
server/src/itime/sync/
├─ __init__.py  # Python 包入口
├─ cleanup_worker.py  # 清理过期变更事件
├─ cursor.py  # 处理增量游标
├─ models.py  # 同步事件表
├─ router.py  # 快照和增量同步接口
├─ schemas.py  # 同步事件数据结构
├─ service.py  # 变更流写入与读取
└─ snapshot.py  # 首次同步和修复用快照
```

#### 任务与项目 · tasks

```text
server/src/itime/tasks/
├─ __init__.py  # Python 包入口
├─ cleanup_worker.py  # 清理到期回收任务
├─ lifecycle_service.py  # 任务删除与恢复
├─ models.py  # 任务、步骤与项目表
├─ progress_service.py  # 更新任务完成进度
├─ router.py  # 任务、步骤与项目接口
├─ schedule_router.py  # 排程与实例接口
├─ schedule_service.py  # 排程规则与重复实例
├─ schemas.py  # 任务请求与响应
└─ service.py  # 处理任务与项目业务
```

#### 服务端测试

数字按源码中的测试函数定义统计。参数化可能产生多次执行，实际结果以测试报告为准。

```text
server/tests/
├─ ai/
│  ├─ tools/
│  │  ├─ __init__.py  # 测试包入口
│  │  ├─ test_registry.py  # 验证工具注册 · 5 个测试定义
│  │  └─ test_schemas.py  # 验证数据结构 · 12 个测试定义
│  ├─ __init__.py  # 测试包入口
│  └─ test_action_proposals.py  # 验证操作提案 · 4 个测试定义
├─ __init__.py  # 测试包入口
├─ conftest.py  # pytest 共享环境和测试夹具
├─ quota_helpers.py  # 额度测试辅助函数
├─ support_app.py  # 仅测试环境使用的应用探针
├─ test_account_deletion_api.py  # 验证账号注销接口 · 10 个测试定义
├─ test_account_deletion_models.py  # 验证账号注销模型 · 2 个测试定义
├─ test_account_deletion_worker.py  # 验证账号注销后台进程 · 4 个测试定义
├─ test_admin_ai_governance.py  # 验证后台 AI 治理 · 2 个测试定义
├─ test_admin_auth.py  # 验证后台认证 · 9 个测试定义
├─ test_admin_management.py  # 验证后台管理 · 4 个测试定义
├─ test_admin_provider_costs.py  # 验证后台供应商成本 · 2 个测试定义
├─ test_admin_quota.py  # 验证后台额度 · 4 个测试定义
├─ test_admin_quota_policy.py  # 验证后台额度策略 · 3 个测试定义
├─ test_agent_provider.py  # 验证 Agent 供应商 · 3 个测试定义
├─ test_agent_timetable_import.py  # 验证 Agent 课表导入 · 3 个测试定义
├─ test_ai_agent_runtime.py  # 验证 AI Agent 运行时 · 2 个测试定义
├─ test_ai_config.py  # 验证 AI 配置 · 9 个测试定义
├─ test_ai_conversation_api.py  # 验证 AI 对话接口 · 3 个测试定义
├─ test_ai_conversation_worker.py  # 验证 AI 对话后台进程 · 12 个测试定义
├─ test_ai_conversations.py  # 验证 AI 对话 · 2 个测试定义
├─ test_ai_documents.py  # 验证 AI 文档 · 4 个测试定义
├─ test_ai_fallback_models.py  # 验证 AI 备用模型 · 2 个测试定义
├─ test_ai_fallback_routing.py  # 验证 AI 备用路由 · 2 个测试定义
├─ test_ai_governance_lifecycle.py  # 验证 AI 治理生命周期 · 5 个测试定义
├─ test_ai_governance_models.py  # 验证 AI 治理模型 · 1 个测试定义
├─ test_ai_jobs.py  # 验证 AI 作业 · 6 个测试定义
├─ test_ai_plan_proposal_api.py  # 验证 AI 计划提案接口 · 6 个测试定义
├─ test_ai_provider_cost_models.py  # 验证 AI 供应商成本模型 · 2 个测试定义
├─ test_ai_usage.py  # 验证 AI 用量 · 6 个测试定义
├─ test_audio_validation.py  # 验证音频校验 · 9 个测试定义
├─ test_auth.py  # 验证认证 · 19 个测试定义
├─ test_calendar_additions.py  # 验证日历追加日程 · 6 个测试定义
├─ test_calendar_ai_import_api.py  # 验证日历 AI 导入接口 · 3 个测试定义
├─ test_calendar_ai_import_models.py  # 验证日历 AI 导入模型 · 2 个测试定义
├─ test_calendar_ai_import_provider.py  # 验证日历 AI 导入供应商 · 5 个测试定义
├─ test_calendar_ai_import_worker.py  # 验证日历 AI 导入后台进程 · 2 个测试定义
├─ test_calendar_exceptions.py  # 验证日历例外 · 8 个测试定义
├─ test_calendar_foundation.py  # 验证日历基础能力 · 6 个测试定义
├─ test_calendar_import_fetcher.py  # 验证日历导入获取 · 5 个测试定义
├─ test_calendar_imports.py  # 验证日历导入 · 8 个测试定义
├─ test_calendar_lifecycle.py  # 验证日历生命周期 · 4 个测试定义
├─ test_calendar_lifecycle_cleanup.py  # 验证日历生命周期清理 · 5 个测试定义
├─ test_calendar_lifecycle_models.py  # 验证日历生命周期模型 · 3 个测试定义
├─ test_calendar_screenshot_imports.py  # 验证日历截图导入 · 6 个测试定义
├─ test_calendar_series.py  # 验证日历系列 · 7 个测试定义
├─ test_calendar_subscription_exception_models.py  # 验证日历订阅例外模型 · 3 个测试定义
├─ test_calendar_subscription_exceptions.py  # 验证日历订阅例外 · 4 个测试定义
├─ test_calendar_subscription_fetcher.py  # 验证日历订阅获取 · 13 个测试定义
├─ test_calendar_subscription_parser.py  # 验证日历订阅解析 · 5 个测试定义
├─ test_calendar_subscriptions.py  # 验证日历订阅 · 8 个测试定义
├─ test_data_export_api.py  # 验证数据导出接口 · 3 个测试定义
├─ test_data_export_archive.py  # 验证数据导出归档 · 4 个测试定义
├─ test_data_export_models.py  # 验证数据导出模型 · 3 个测试定义
├─ test_data_export_snapshot.py  # 验证数据导出快照 · 5 个测试定义
├─ test_data_export_worker.py  # 验证数据导出后台进程 · 4 个测试定义
├─ test_difficulties.py  # 验证困难记录 · 3 个测试定义
├─ test_execution_cleanup.py  # 验证执行清理 · 4 个测试定义
├─ test_execution_models.py  # 验证执行模型 · 5 个测试定义
├─ test_execution_revisions.py  # 验证执行修订 · 5 个测试定义
├─ test_focus_sessions.py  # 验证专注会话 · 7 个测试定义
├─ test_focus_task_progress.py  # 验证专注任务进度 · 5 个测试定义
├─ test_foundation.py  # 验证基础能力 · 10 个测试定义
├─ test_image_validation.py  # 验证图片校验 · 10 个测试定义
├─ test_learning.py  # 验证学习推荐 · 3 个测试定义
├─ test_memories.py  # 验证长期记忆 · 7 个测试定义
├─ test_memory_context.py  # 验证记忆上下文 · 1 个测试定义
├─ test_performance_ai_isolation.py  # 验证性能 AI 隔离 · 4 个测试定义
├─ test_performance_async.py  # 验证性能异步 · 3 个测试定义
├─ test_performance_maintenance.py  # 验证性能维护 · 2 个测试定义
├─ test_performance_queues.py  # 验证性能队列 · 3 个测试定义
├─ test_performance_report.py  # 验证性能报告 · 12 个测试定义
├─ test_performance_runtime.py  # 验证性能运行时 · 3 个测试定义
├─ test_performance_safety.py  # 验证性能安全约束 · 7 个测试定义
├─ test_performance_sampler.py  # 验证性能采样 · 7 个测试定义
├─ test_performance_seed.py  # 验证性能数据准备 · 6 个测试定义
├─ test_performance_smoke.py  # 验证性能冒烟 · 11 个测试定义
├─ test_performance_workloads.py  # 验证性能工作负载 · 7 个测试定义
├─ test_personalization.py  # 验证个性化 · 5 个测试定义
├─ test_plan_proposals.py  # 验证计划提案 · 7 个测试定义
├─ test_plan_source_conflict_models.py  # 验证计划来源冲突模型 · 2 个测试定义
├─ test_plan_source_conflicts.py  # 验证计划来源冲突 · 10 个测试定义
├─ test_plan_validation.py  # 验证计划校验 · 22 个测试定义
├─ test_plan_versions.py  # 验证计划版本 · 4 个测试定义
├─ test_planning_api.py  # 验证规划接口 · 8 个测试定义
├─ test_planning_inputs.py  # 验证规划输入 · 10 个测试定义
├─ test_planning_models.py  # 验证规划模型 · 6 个测试定义
├─ test_planning_provider.py  # 验证规划供应商 · 13 个测试定义
├─ test_planning_worker.py  # 验证规划后台进程 · 6 个测试定义
├─ test_privacy_settings.py  # 验证隐私设置 · 2 个测试定义
├─ test_public_link_api.py  # 验证公开链接接口 · 3 个测试定义
├─ test_public_link_context.py  # 验证公开链接上下文 · 6 个测试定义
├─ test_public_link_fetcher.py  # 验证公开链接获取 · 8 个测试定义
├─ test_public_link_models.py  # 验证公开链接模型 · 2 个测试定义
├─ test_public_link_parser.py  # 验证公开链接解析 · 7 个测试定义
├─ test_public_link_service.py  # 验证公开链接服务 · 6 个测试定义
├─ test_quota_api.py  # 验证额度接口 · 1 个测试定义
├─ test_quota_models.py  # 验证额度模型 · 2 个测试定义
├─ test_quota_service.py  # 验证额度服务 · 5 个测试定义
├─ test_recovery_finalize.py  # 验证恢复收尾 · 4 个测试定义
├─ test_recovery_integration.py  # 验证恢复集成 · 8 个测试定义
├─ test_recovery_ledger.py  # 验证恢复台账 · 3 个测试定义
├─ test_recovery_replay.py  # 验证恢复重放 · 3 个测试定义
├─ test_recovery_report.py  # 验证恢复报告 · 8 个测试定义
├─ test_recovery_runtime.py  # 验证恢复运行时 · 4 个测试定义
├─ test_recovery_safety.py  # 验证恢复安全约束 · 8 个测试定义
├─ test_restricted_http.py  # 验证受限 HTTP · 11 个测试定义
├─ test_review_annotations.py  # 验证复盘批注 · 2 个测试定义
├─ test_review_cleanup.py  # 验证复盘清理 · 1 个测试定义
├─ test_review_models.py  # 验证复盘模型 · 4 个测试定义
├─ test_review_provider.py  # 验证复盘供应商 · 6 个测试定义
├─ test_review_sessions.py  # 验证复盘会话 · 3 个测试定义
├─ test_review_worker.py  # 验证复盘后台进程 · 2 个测试定义
├─ test_statistics_api.py  # 验证统计接口 · 4 个测试定义
├─ test_statistics_time_math.py  # 验证统计时间换算 · 6 个测试定义
├─ test_sync_event_coverage.py  # 验证同步事件覆盖 · 2 个测试定义
├─ test_sync_feed.py  # 验证同步变更流 · 3 个测试定义
├─ test_sync_models.py  # 验证同步模型 · 2 个测试定义
├─ test_sync_snapshot.py  # 验证同步快照 · 4 个测试定义
├─ test_sync_task_completion.py  # 验证同步任务完成 · 2 个测试定义
├─ test_task_lifecycle.py  # 验证任务生命周期 · 9 个测试定义
├─ test_task_schedules.py  # 验证任务排程 · 9 个测试定义
├─ test_tasks.py  # 验证任务 · 5 个测试定义
├─ test_voice_transcription_api.py  # 验证语音转写接口 · 5 个测试定义
├─ test_voice_transcription_models.py  # 验证语音转写模型 · 2 个测试定义
├─ test_voice_transcription_worker.py  # 验证语音转写后台进程 · 11 个测试定义
└─ web_environment.py  # 为浏览器测试启动隔离服务与前端
```

### 网页端与管理后台

[返回目录速查](#目录速查)

当前主导航包含学习、日历、任务和 AI。规划、专注、复盘与统计的旧地址由 [main.ts](web/src/main.ts) 重定向，保留的样式或接口文件不一定对应一个独立页面。

```text
web/
├─ public/
│  └─ pcm-recorder-worklet.js  # 浏览器音频线程采集 PCM
├─ Dockerfile.prod  # 前端构建与静态站点镜像
├─ index.html  # 浏览器 HTML 入口
├─ nginx.conf  # 静态资源、路由回退与 API 转发
├─ package.json  # pnpm 版本、依赖与开发构建脚本
├─ playwright.config.ts  # 常规 Playwright 配置
├─ playwright.deepseek.config.ts  # 真实模型专项配置
├─ playwright.performance.config.ts  # 性能场景浏览器配置
├─ playwright.recovery.config.ts  # 恢复演练浏览器配置
├─ pnpm-lock.yaml  # 精确依赖解析结果
├─ pnpm-workspace.yaml  # pnpm 工作区设置
├─ tsconfig.json  # TypeScript 类型检查选项
└─ vite.config.ts  # Vite 构建、插件及开发服务配置
```

#### 页面与共享样式

```text
web/src/
├─ pages/
│  ├─ AIPage.vue  # AI 会话与提案
│  ├─ AdminAuthPage.vue  # 管理员登录与认证
│  ├─ AdminPage.vue  # 后台管理工作区
│  ├─ AuthPage.vue  # 用户注册、登录与密码找回
│  ├─ CalendarPage.vue  # 日历、课表与导入
│  ├─ DemoPage.vue  # 公开演示
│  ├─ LearningPage.vue  # 学习、日志、项目和课程资料
│  ├─ NotFoundPage.vue  # 未找到页面
│  ├─ ProductPage.vue  # 产品公开首页
│  ├─ SettingsPage.vue  # 用户设置
│  └─ TaskWorkspacePage.vue  # 任务、项目和任务详情
├─ shell/
│  ├─ AppShell.vue  # 登录后页面框架
│  ├─ app-shell.css  # 页面框架样式
│  └─ useAppShell.ts  # 导航与页面框架状态
├─ App.vue  # 根组件
├─ ai-workspace.css  # AI 对话工作区样式
├─ auto-imports.d.ts  # 自动导入类型声明
├─ calendar-hub.css  # 日历工作区布局
├─ calendar-page.css  # 日历页面样式
├─ calendar.css  # 日历通用样式
├─ components.d.ts  # 组件类型声明
├─ demo.css  # 演示页样式
├─ element-plus-theme.css  # Element Plus 主题覆盖
├─ learning.css  # 学习五页样式
├─ m3.css  # Material 3 视觉样式
├─ main.ts  # 创建 Vue 应用并注册路由和重定向
├─ planning.css  # 规划展示样式
├─ public-site.css  # 公共网站样式
├─ reviews.css  # 复盘内容样式
├─ statistics.css  # 统计内容样式
├─ style.css  # 全局样式入口
└─ tokens.css  # 设计变量与基础样式
```

#### 可复用组件

```text
web/src/components/
├─ AIUsageBar.vue  # AI 用量展示条
├─ AccountMenu.vue  # 账号菜单
├─ AdminAISettings.vue  # 后台 AI 配置
├─ AdminAuditEvents.vue  # 审计事件列表
├─ AdminBodyLogs.vue  # 正文日志查看
├─ AdminPasswordSettings.vue  # 管理员密码设置
├─ AdminProviderCosts.vue  # 供应商成本展示
├─ AdminQualitySamples.vue  # 后台质检样本
├─ AdminQuotaManagement.vue  # 额度策略管理
├─ AdminRecoverySettings.vue  # 管理员恢复设置
├─ AdminRegistrationSettings.vue  # 注册策略设置
├─ AdminUserManagement.vue  # 用户管理
├─ AgentProposalMessageCard.vue  # Agent 提案消息卡
├─ AppearanceControls.vue  # 主题与显示偏好
├─ CalendarGrid.vue  # 日历网格
├─ CalendarImportCandidateEditor.vue  # 校对导入候选
├─ CalendarImportDialog.vue  # 课表导入弹窗
├─ CalendarNavigation.vue  # 日历视图切换
├─ CalendarOccurrencePanel.vue  # 单次日程详情
├─ CalendarSeriesDialog.vue  # 重复日程编辑
├─ CalendarSettingsDialog.vue  # 学期与日历设置
├─ CalendarSubscriptionManager.vue  # ICS 订阅管理
├─ CalendarTrashDialog.vue  # 日历回收站
├─ ConfirmDialog.vue  # 通用确认弹窗
├─ ConversationComposer.vue  # 对话输入和附件
├─ ConversationHeader.vue  # 当前会话标题栏
├─ ConversationSidebar.vue  # 历史会话列表
├─ ConversationViewport.vue  # 消息滚动区
├─ CourseActionProposalCard.vue  # 课程操作提案
├─ DifficultyPanel.vue  # 困难记录面板
├─ FormField.vue  # 表单字段包装
├─ LearningCoursePicker.vue  # 学习课程选择器
├─ LearningJournal.vue  # 学习日志编辑与回顾
├─ MarkdownMessage.vue  # 渲染 Markdown 消息
├─ MemorySettingsPanel.vue  # 长期记忆管理
├─ PasswordSettings.vue  # 用户密码设置
├─ ProductNavigation.vue  # 产品主导航
├─ ProposalMessageCard.vue  # 提案消息展示
├─ PublicSiteFooter.vue  # 公共页页脚
├─ PublicSiteHeader.vue  # 公共页页头
├─ QuickTaskDialog.vue  # 快速创建任务
├─ RecoveryCodesPanel.vue  # 恢复码面板
├─ StatisticsNavigation.vue  # 统计视图导航
├─ StatusMessage.vue  # 状态反馈提示
├─ StudyPlanner.vue  # 学习项目规划与转待办
├─ SyncStatusIndicator.vue  # 同步状态提示
├─ TaskActionProposalCard.vue  # 任务操作提案
├─ TaskScheduleEditor.vue  # 任务排程编辑
├─ TaskTrashDialog.vue  # 任务回收站
├─ TermActionProposalCard.vue  # 学期操作提案
├─ ThinkingTrace.vue  # 推理过程展示
├─ TimetableBoard.vue  # 周课表面板
├─ TimetableCoursesProposalCard.vue  # 课表课程批量提案
├─ TimetableEventDialog.vue  # 课表事件编辑
├─ TimetableImportMessageCard.vue  # 导入候选消息卡
└─ VoiceTranscriptionControl.vue  # 语音转写控件
```

#### 接口与客户端逻辑

```text
web/src/lib/
├─ account-deletion.ts  # 注销申请与撤销
├─ admin-ai.ts  # 后台 AI 配置请求
├─ admin-costs.ts  # 成本查询
├─ admin-governance.ts  # 日志和质检管理
├─ admin-management.ts  # 后台用户管理
├─ admin-quota.ts  # 后台额度策略
├─ admin.ts  # 管理员会话与认证
├─ agent-proposals.ts  # Agent 提案数据处理
├─ ai-documents.ts  # 对话文档附件
├─ ai-jobs.ts  # AI 作业状态
├─ api.ts  # 统一 HTTP 请求和错误处理
├─ appearance.ts  # 主题与外观设置
├─ audio-recorder.ts  # 浏览器录音
├─ auth.ts  # 用户认证与会话
├─ calendar-imports.ts  # 课表导入请求
├─ calendar-subscriptions.ts  # 日历订阅请求
├─ calendar.ts  # 日历、学期和系列接口
├─ conversations.ts  # 对话消息与流式请求
├─ data-cache.ts  # 本地业务数据缓存
├─ data-exports.ts  # 用户数据导出请求
├─ execution.ts  # 专注会话与困难记录
├─ focus-queue.ts  # 专注操作离线队列
├─ learning.ts  # 学习资料、推荐与计时
├─ markdown.ts  # Markdown 解析和清理
├─ memories.ts  # 长期记忆接口
├─ pcm-wav.ts  # PCM 转 WAV
├─ plans.ts  # 日周规划接口
├─ privacy-settings.ts  # 隐私偏好
├─ product-navigation.ts  # 主导航定义与页面归类
├─ quota.ts  # 用户额度查询
├─ reviews.ts  # 复盘接口
├─ statistics.ts  # 统计数据请求
├─ study.ts  # 日志与学习项目接口
├─ sync-queue.ts  # 离线操作队列
├─ sync.ts  # 跨端同步与刷新
├─ task-schedules.ts  # 任务排程请求
├─ tasks.ts  # 任务与项目接口
├─ timetable.ts  # 课表视图数据处理
├─ tool-proposals.ts  # 工具提案请求
├─ use-sync-refresh.ts  # 响应同步事件的刷新逻辑
├─ voice-transcriptions.ts  # 语音转写请求
└─ voice.ts  # 语音输入处理
```

#### 浏览器流程测试

```text
web/e2e/
├─ helpers/
│  └─ product-navigation.ts  # 复用产品导航操作
├─ account-deletion.spec.ts  # 浏览器用例 · 账号注销
├─ admin-auth.spec.ts  # 浏览器用例 · 管理员认证
├─ admin-management.spec.ts  # 浏览器用例 · 后台用户管理
├─ ai-conversations.spec.ts  # 浏览器用例 · AI 会话
├─ ai-timetable-import.spec.ts  # 浏览器用例 · AI 课表导入
├─ auth.spec.ts  # 浏览器用例 · 注册登录
├─ calendar-imports.spec.ts  # 浏览器用例 · 日历导入
├─ calendar-lifecycle.spec.ts  # 浏览器用例 · 日历回收与恢复
├─ calendar-subscriptions.spec.ts  # 浏览器用例 · ICS 订阅
├─ calendar.spec.ts  # 浏览器用例 · 日历工作区
├─ chat-first-visual.spec.ts  # 浏览器用例 · 对话界面视觉回归
├─ data-exports.spec.ts  # 浏览器用例 · 个人数据导出
├─ deepseek-live.spec.ts  # 浏览器用例 · 真实 DeepSeek 调用
├─ full-user-journey.spec.ts  # 浏览器用例 · 完整用户流程
├─ learning.spec.ts  # 浏览器用例 · 学习推荐、日志与项目
├─ memories.spec.ts  # 浏览器用例 · 长期记忆
├─ performance-under-load.spec.ts  # 浏览器用例 · 负载下的交互
├─ planning.spec.ts  # 浏览器用例 · 日周规划
├─ privacy-governance.spec.ts  # 浏览器用例 · 隐私与质检
├─ public-links.spec.ts  # 浏览器用例 · 公开链接
├─ public.spec.ts  # 浏览器用例 · 公共页面
├─ quota.spec.ts  # 浏览器用例 · 额度管理
├─ recovery-after-restore.spec.ts  # 浏览器用例 · 恢复后业务检查
├─ reviews.spec.ts  # 浏览器用例 · 复盘
├─ settings-page.spec.ts  # 浏览器用例 · 设置页
├─ statistics.spec.ts  # 浏览器用例 · 个人统计
├─ sync.spec.ts  # 浏览器用例 · 多端同步
├─ task-lifecycle.spec.ts  # 浏览器用例 · 任务回收与恢复
├─ tasks.spec.ts  # 浏览器用例 · 任务管理
├─ ui-components.spec.ts  # 浏览器用例 · 通用界面组件
├─ ux-07-app-shell.spec.ts  # 浏览器用例 · 主导航与页面容器
└─ voice-transcriptions.spec.ts  # 浏览器用例 · 语音转写
```

### 原生安卓客户端

[返回目录速查](#目录速查)

`main` 存放应用代码与资源，`debug` 和 `home` 提供特定构建需要的清单或资源。`test` 是 JVM 单元测试，`androidTest` 需要 Android 设备或模拟器。测试目录里的 JSON 是模拟接口返回结构的样本。

```text
android/
├─ app/
│  ├─ schemas/
│  │  └─ com.itime.app.data.local.ItimeDatabase/
│  │     └─ 1.json  # Room 数据库 v1 结构快照，供核对表、列和索引
│  └─ build.gradle.kts  # 应用标识、版本、SDK、依赖、Room 输出和家庭版资源配置
├─ gradle/
│  ├─ wrapper/
│  │  ├─ gradle-wrapper.jar  # Gradle 启动程序二进制
│  │  └─ gradle-wrapper.properties  # 指定 Gradle 发行版
│  └─ libs.versions.toml  # 插件与依赖版本目录
├─ .gitignore  # Android 构建与本机文件排除项
├─ build.gradle.kts  # 项目级 Gradle 插件设置
├─ gradle.properties  # Gradle 构建属性
├─ gradlew  # 类 Unix Gradle 启动器
├─ gradlew.bat  # Windows Gradle 启动器
└─ settings.gradle.kts  # 依赖仓库与模块注册
```

#### Android androidTest

```text
android/app/src/androidTest/
└─ java/
   └─ com/
      └─ itime/
         └─ app/
            ├─ data/
            │  └─ local/
            │     └─ ItimeDatabaseTest.kt  # 设备端测试 · Room 数据库
            ├─ AiErrorBarTest.kt  # 设备端测试 · AI 错误栏
            ├─ DayCellSemanticsTest.kt  # 设备端测试 · 日期格无障碍语义
            ├─ LoginScreenTest.kt  # 设备端测试 · 登录界面
            ├─ ProposalCardTest.kt  # 设备端测试 · 提案卡片
            ├─ SyncComponentsTest.kt  # 设备端测试 · 同步界面组件
            ├─ TaskDetailSheetTest.kt  # 设备端测试 · 任务详情弹层
            └─ TaskRowTest.kt  # 设备端测试 · 任务行
```

#### Android debug

```text
android/app/src/debug/
└─ AndroidManifest.xml  # 调试构建清单
```

#### Android home

```text
android/app/src/home/
├─ res/
│  ├─ values/
│  │  └─ strings.xml  # 家庭版文案资源
│  └─ xml/
│     └─ home_network.xml  # 家庭版网络信任配置
└─ AndroidManifest.xml  # 家庭版应用清单
```

#### Android main

```text
android/app/src/main/
├─ java/
│  └─ com/
│     └─ itime/
│        └─ app/
│           ├─ core/
│           │  └─ Times.kt  # 时间格式与日期工具
│           ├─ data/
│           │  ├─ local/
│           │  │  ├─ Daos.kt  # Room 数据访问接口
│           │  │  ├─ Entities.kt  # 本地表与待同步记录
│           │  │  ├─ ItimeDatabase.kt  # Room 数据库定义
│           │  │  └─ Mappers.kt  # 实体与业务对象转换
│           │  ├─ remote/
│           │  │  ├─ AiDtos.kt  # AI 接口传输对象
│           │  │  ├─ ApiException.kt  # 接口异常表示
│           │  │  ├─ CalendarImportDtos.kt  # 导入批次与候选结构
│           │  │  ├─ Dto.kt  # 通用响应对象
│           │  │  ├─ ItimeApi.kt  # 服务端 API 声明
│           │  │  ├─ MemoryDtos.kt  # 长期记忆传输对象
│           │  │  └─ Requests.kt  # 请求参数对象
│           │  ├─ repository/
│           │  │  ├─ AiRepository.kt  # AI 对话与提案
│           │  │  ├─ AuthRepository.kt  # 登录与账号会话
│           │  │  ├─ CalendarImportRepository.kt  # 课表截图导入与确认
│           │  │  ├─ CalendarRepository.kt  # 日历、学期与课程读写
│           │  │  └─ TaskRepository.kt  # 任务与项目读写
│           │  ├─ session/
│           │  │  └─ SessionStore.kt  # 本机会话状态保存
│           │  ├─ sync/
│           │  │  ├─ Payloads.kt  # 同步消息内容转换
│           │  │  ├─ SyncEngine.kt  # 协调快照、增量与待传队列
│           │  │  └─ SyncWorker.kt  # 后台同步任务
│           │  └─ SyncStatus.kt  # 同步状态表示
│           ├─ domain/
│           │  ├─ Agenda.kt  # 汇总日程视图
│           │  ├─ BaseUrl.kt  # 服务地址校验
│           │  ├─ Drafts.kt  # 编辑草稿
│           │  ├─ SyncBackoff.kt  # 失败重试间隔
│           │  ├─ TermPeriods.kt  # 节次表换算
│           │  ├─ Terms.kt  # 学期规则与查重
│           │  └─ WeekNumbers.kt  # 计算周次
│           ├─ ui/
│           │  ├─ ai/
│           │  │  ├─ AiErrorBar.kt  # AI 错误提示条
│           │  │  ├─ ProposalCard.kt  # 提案确认卡片
│           │  │  └─ ProposalFormat.kt  # 提案文案格式化
│           │  ├─ components/
│           │  │  ├─ Components.kt  # 通用 Compose 组件
│           │  │  ├─ TaskDetailSheet.kt  # 任务详情弹层
│           │  │  └─ TaskRow.kt  # 任务列表行
│           │  ├─ nav/
│           │  │  └─ Destinations.kt  # 导航目的地
│           │  ├─ screens/
│           │  │  ├─ ai/
│           │  │  │  ├─ AiImageFiles.kt  # 准备对话图片文件
│           │  │  │  └─ AiScreen.kt  # 对话、附件与提案界面
│           │  │  ├─ auth/
│           │  │  │  └─ LoginScreen.kt  # 登录界面
│           │  │  ├─ calendar/
│           │  │  │  ├─ CalendarImportSheet.kt  # 截图导入与候选确认
│           │  │  │  ├─ CalendarScreen.kt  # 日历主界面
│           │  │  │  ├─ DayCell.kt  # 日期单元格
│           │  │  │  ├─ ImportImage.kt  # 读取和准备导入图片
│           │  │  │  ├─ SeriesEditorSheet.kt  # 编辑课程和重复安排
│           │  │  │  └─ TermManagement.kt  # 学期列表与节次管理
│           │  │  ├─ settings/
│           │  │  │  ├─ MemoryScreen.kt  # 长期记忆界面
│           │  │  │  └─ SettingsScreen.kt  # 设置界面
│           │  │  ├─ tasks/
│           │  │  │  ├─ TaskEditorSheet.kt  # 编辑任务弹层
│           │  │  │  └─ TasksScreen.kt  # 任务列表界面
│           │  │  └─ today/
│           │  │     └─ TodayScreen.kt  # 今日任务与日程
│           │  ├─ theme/
│           │  │  ├─ Color.kt  # 主题颜色
│           │  │  └─ Theme.kt  # Compose 应用主题
│           │  └─ ItimeApp.kt  # 根界面和自适应导航
│           ├─ AppContainer.kt  # 装配数据库、API 与仓库依赖
│           ├─ ItimeApplication.kt  # 应用进程初始化
│           └─ MainActivity.kt  # Android 启动 Activity 和 Compose 容器
├─ res/
│  ├─ drawable/
│  │  └─ ic_launcher_foreground.xml  # 启动图标前景
│  ├─ mipmap-anydpi/
│  │  └─ ic_launcher.xml  # 自适应启动图标
│  ├─ values/
│  │  ├─ colors.xml  # 颜色资源
│  │  ├─ strings.xml  # 应用文案
│  │  └─ themes.xml  # 基础主题
│  ├─ values-night/
│  │  └─ themes.xml  # 夜间主题
│  └─ xml/
│     └─ data_extraction_rules.xml  # 系统备份与数据迁移规则
└─ AndroidManifest.xml  # 应用组件、权限及启动 Activity
```

#### Android test

```text
android/app/src/test/
├─ java/
│  └─ com/
│     └─ itime/
│        └─ app/
│           ├─ data/
│           │  ├─ remote/
│           │  │  ├─ RegisterResponseTest.kt  # JVM 测试 · 注册响应解析
│           │  │  └─ ServerContractTest.kt  # JVM 测试 · 服务端 JSON 与客户端类型兼容性
│           │  ├─ sync/
│           │  │  └─ PayloadsTest.kt  # JVM 测试 · 同步载荷
│           │  └─ MappersTest.kt  # JVM 测试 · 本地数据映射
│           ├─ domain/
│           │  ├─ AgendaTest.kt  # JVM 测试 · 日程汇总
│           │  ├─ BaseUrlTest.kt  # JVM 测试 · 服务器地址
│           │  ├─ SyncBackoffTest.kt  # JVM 测试 · 同步退避
│           │  ├─ TermPeriodsTest.kt  # JVM 测试 · 节次换算
│           │  ├─ TermsTest.kt  # JVM 测试 · 学期规则
│           │  └─ WeekNumbersTest.kt  # JVM 测试 · 周次
│           └─ ui/
│              └─ ai/
│                 └─ ProposalFormatTest.kt  # JVM 测试 · 提案格式
└─ resources/
   └─ fixtures/
      ├─ ai_conversation_created.json  # 接口样本 · 新建会话，字段示例 operation_id、conversation
      ├─ ai_conversations_one.json  # 接口样本 · 单条会话列表，字段示例 items、next_cursor
      ├─ ai_messages_empty.json  # 接口样本 · 空消息列表，字段示例 conversation、items
      ├─ calendar_import_created.json  # 接口样本 · 创建导入批次及作业，字段示例 operation_id、batch
      ├─ calendar_import_detail.json  # 接口样本 · 导入详情和候选，字段示例 batch、candidates
      ├─ login.json  # 接口样本 · 登录成功，字段示例 user、session_id
      ├─ me.json  # 接口样本 · 当前用户与会话，字段示例 user、session_id
      ├─ policy.json  # 接口样本 · 账号密码策略，字段示例 password_min_length、password_max_length
      ├─ projects_one.json  # 接口样本 · 单项目列表，字段示例 items、next_cursor
      ├─ series_empty.json  # 接口样本 · 空日历系列，字段示例 items、next_cursor
      ├─ sync_changes.json  # 接口样本 · 增量事件及游标，字段示例 events、next_cursor
      ├─ sync_entity.json  # 接口样本 · 单个同步实体，字段示例 entity_type、entity_id
      ├─ sync_snapshot.json  # 接口样本 · 首次同步快照，字段示例 cursor、server_time
      ├─ task_get.json  # 接口样本 · 任务详情，字段示例 task
      ├─ tasks_one.json  # 接口样本 · 单任务列表，字段示例 items、next_cursor
      ├─ terms.json  # 接口样本 · 学期列表，字段示例 items、next_cursor
      └─ time_settings.json  # 接口样本 · 时间偏好，字段示例 settings
```

### 开发与本机工具

[返回目录速查](#目录速查)


```text
scripts/
├─ ai/
│  ├─ tests/
│  │  └─ test_ai_tools.py  # 验证文档工具、模板与检查流程
│  ├─ README.md  # 工具命令与用法
│  ├─ check_docs.py  # 检查计划和日志结构
│  ├─ check_files.py  # 检查文件命名和仓库规范
│  ├─ check_links.py  # 检查相对链接及标题锚点
│  ├─ cli.py  # 统一命令行分发入口
│  ├─ common.py  # 项目路径与公共工具函数
│  ├─ plan_index.py  # 维护计划索引
│  ├─ scaffold.py  # 生成计划或日志骨架
│  └─ verify.py  # 组合检查任务并汇总结果
├─ ai.ps1  # PowerShell 工具入口
├─ ai.sh  # 类 Unix 系统工具入口
├─ bootstrap.py  # 初始化本地开发环境
├─ create_home_admin.py  # 本机管理员创建程序
├─ home_keys.py  # 本机密钥与证书相关辅助逻辑
├─ itime-home.ico  # 本机启动图标
├─ itime_home.py  # 管理本机服务、资源及访问地址
└─ sign_home.ps1  # 本机版签名辅助脚本
```

### 项目文档

[返回目录速查](#目录速查)

现行要求从[需求规格](doc/需求/iTime-需求规格说明书.md)开始。实施计划记录任务和状态，验收日志记录实际执行，档案保留旧版细目。

```text
doc/
├─ 架构/
│  └─ iTime-ADR架构决策文档.md  # 架构取舍与决策状态
├─ 档案/
│  └─ 实施细目/
│     ├─ iTime-AI Agent对话编排实施计划.md  # 历史实施细目 · AI Agent对话编排
│     ├─ iTime-AI课表统一导入实施计划.md  # 历史实施细目 · AI课表统一导入
│     ├─ iTime-ChatFirst界面重构实施计划.md  # 历史实施细目 · ChatFirst界面重构
│     ├─ iTime-ElementPlus与文案迁移实施计划.md  # 历史实施细目 · ElementPlus与文案迁移
│     ├─ iTime-M3任务实例补做Web实施计划.md  # 历史实施细目 · M3任务实例补做Web
│     ├─ iTime-M3时间课表实施计划.md  # 历史实施细目 · M3时间课表
│     ├─ iTime-M3订阅Occurrence单次例外实施计划.md  # 历史实施细目 · M3订阅Occurrence单次例外
│     ├─ iTime-M4AI备用服务路由实施计划.md  # 历史实施细目 · M4AI备用服务路由
│     ├─ iTime-M4全局AI对话实施计划.md  # 历史实施细目 · M4全局AI对话
│     ├─ iTime-M4公开链接实施计划.md  # 历史实施细目 · M4公开链接
│     ├─ iTime-M4用户额度账本实施计划.md  # 历史实施细目 · M4用户额度账本
│     ├─ iTime-M5执行与困难实施计划.md  # 历史实施细目 · M5执行与困难
│     ├─ iTime-M5提案与规划实施计划.md  # 历史实施细目 · M5提案与规划
│     ├─ iTime-M5订阅来源计划冲突实施计划.md  # 历史实施细目 · M5订阅来源计划冲突
│     ├─ iTime-M6个人统计实施计划.md  # 历史实施细目 · M6个人统计
│     ├─ iTime-M6任务与困难语音转写实施计划.md  # 历史实施细目 · M6任务与困难语音转写
│     ├─ iTime-M6复盘与记忆实施计划.md  # 历史实施细目 · M6复盘与记忆
│     ├─ iTime-M6日历生命周期实施计划.md  # 历史实施细目 · M6日历生命周期
│     ├─ iTime-M6本人数据导出实施计划.md  # 历史实施细目 · M6本人数据导出
│     ├─ iTime-M6账号注销实施计划.md  # 历史实施细目 · M6账号注销
│     ├─ iTime-M6通用同步实施计划.md  # 历史实施细目 · M6通用同步
│     ├─ iTime-M7完整Web闭环实施计划.md  # 历史实施细目 · M7完整Web闭环
│     ├─ iTime-M8备份与恢复实施计划.md  # 历史实施细目 · M8备份与恢复
│     ├─ iTime-M8性能与容量基线实施计划.md  # 历史实施细目 · M8性能与容量基线
│     └─ iTime-邮箱验证与DeepSeek接入实施计划.md  # 历史实施细目 · 邮箱验证与DeepSeek接入
├─ 测试/
│  └─ iTime-测试方案与测试用例.md  # 按编号查找测试场景、期望和验证边界
├─ 规范/
│  ├─ 模板/
│  │  ├─ 日志条目.md  # 填写执行环境、结果与证据
│  │  └─ 计划.md  # 填写目标、任务和完成情况
│  ├─ AI控制层规范.md  # 协作约束与检查规则
│  ├─ README.md  # 规范索引
│  └─ 代码与文件规范.md  # 文件组织及代码要求
├─ 计划/
│  ├─ README.md  # 计划状态与证据入口
│  ├─ iTime-AI Agent对话编排实施计划.md  # AI Agent对话编排的任务、阶段与完成情况
│  ├─ iTime-AI课表统一导入实施计划.md  # AI课表统一导入的任务、阶段与完成情况
│  ├─ iTime-ChatFirst界面重构实施计划.md  # ChatFirst界面重构的任务、阶段与完成情况
│  ├─ iTime-ElementPlus与文案迁移实施计划.md  # ElementPlus与文案迁移的任务、阶段与完成情况
│  ├─ iTime-M3任务实例补做Web实施计划.md  # M3任务实例补做Web的任务、阶段与完成情况
│  ├─ iTime-M3时间课表实施计划.md  # M3时间课表的任务、阶段与完成情况
│  ├─ iTime-M3订阅Occurrence单次例外实施计划.md  # M3订阅Occurrence单次例外的任务、阶段与完成情况
│  ├─ iTime-M4AI备用服务路由实施计划.md  # M4AI备用服务路由的任务、阶段与完成情况
│  ├─ iTime-M4全局AI对话实施计划.md  # M4全局AI对话的任务、阶段与完成情况
│  ├─ iTime-M4公开链接实施计划.md  # M4公开链接的任务、阶段与完成情况
│  ├─ iTime-M4用户额度账本实施计划.md  # M4用户额度账本的任务、阶段与完成情况
│  ├─ iTime-M5执行与困难实施计划.md  # M5执行与困难的任务、阶段与完成情况
│  ├─ iTime-M5提案与规划实施计划.md  # M5提案与规划的任务、阶段与完成情况
│  ├─ iTime-M5订阅来源计划冲突实施计划.md  # M5订阅来源计划冲突的任务、阶段与完成情况
│  ├─ iTime-M6个人统计实施计划.md  # M6个人统计的任务、阶段与完成情况
│  ├─ iTime-M6任务与困难语音转写实施计划.md  # M6任务与困难语音转写的任务、阶段与完成情况
│  ├─ iTime-M6复盘与记忆实施计划.md  # M6复盘与记忆的任务、阶段与完成情况
│  ├─ iTime-M6日历生命周期实施计划.md  # M6日历生命周期的任务、阶段与完成情况
│  ├─ iTime-M6本人数据导出实施计划.md  # M6本人数据导出的任务、阶段与完成情况
│  ├─ iTime-M6账号注销实施计划.md  # M6账号注销的任务、阶段与完成情况
│  ├─ iTime-M6通用同步实施计划.md  # M6通用同步的任务、阶段与完成情况
│  ├─ iTime-M7完整Web闭环实施计划.md  # M7完整Web闭环的任务、阶段与完成情况
│  ├─ iTime-M8备份与恢复实施计划.md  # M8备份与恢复的任务、阶段与完成情况
│  ├─ iTime-M8性能与容量基线实施计划.md  # M8性能与容量基线的任务、阶段与完成情况
│  ├─ iTime-learning实施计划.md  # learning的任务、阶段与完成情况
│  ├─ iTime-开发总计划.md  # 开发总计划的任务、阶段与完成情况
│  └─ iTime-邮箱验证与DeepSeek接入实施计划.md  # 邮箱验证与DeepSeek接入的任务、阶段与完成情况
├─ 设计/
│  ├─ iTime-AI Agent对话编排设计.md  # Agent 如何调度对话、工具与审批
│  ├─ iTime-AI作业与临时媒体设计.md  # 异步作业状态和临时媒体保留规则
│  ├─ iTime-AI备用服务路由设计.md  # 模型主备切换与失败处理
│  ├─ iTime-AI提案与日周规划设计.md  # 规划生成、提案确认与写入
│  ├─ iTime-AI文档附件设计.md  # 文档读取与对话上下文
│  ├─ iTime-AI日志与质检设计.md  # 正文日志与质检样本管理
│  ├─ iTime-AI课表统一导入设计.md  # 多种课表来源如何进入候选确认
│  ├─ iTime-AI额度与成本账本设计.md  # 用量计价、额度预留和结算
│  ├─ iTime-ChatFirst界面重构设计.md  # 对话优先的导航改版记录
│  ├─ iTime-ICS订阅设计.md  # 日历源订阅、解析与刷新
│  ├─ iTime-M8备份与恢复设计.md  # 备份恢复的历史设计
│  ├─ iTime-M8性能与容量基线设计.md  # 固定资源下的负载和指标
│  ├─ iTime-Web组件库迁移与文案设计.md  # 组件库替换与界面文案
│  ├─ iTime-个人统计设计.md  # 指标口径及跨日计算
│  ├─ iTime-个性化学习推荐.md  # 课程资料、学习日志、推荐和项目接口
│  ├─ iTime-个性化学习推荐使用说明.md  # 五个学习页面的操作指引
│  ├─ iTime-任务与困难语音转写设计.md  # 录音、校对和文字提交
│  ├─ iTime-任务核心服务设计.md  # 任务、项目、步骤与实例
│  ├─ iTime-任务生命周期设计.md  # 归档、回收和恢复规则
│  ├─ iTime-全局AI对话设计.md  # 会话、消息及模型响应
│  ├─ iTime-公开链接读取设计.md  # 任务链接内容读取边界
│  ├─ iTime-复盘与记忆设计.md  # 复盘事实、报告与记忆候选
│  ├─ iTime-执行与困难设计.md  # 计时状态、补记和困难记录
│  ├─ iTime-文案规范.md  # 产品用词与提示语规范
│  ├─ iTime-日历生命周期设计.md  # 日历对象的删除与恢复
│  ├─ iTime-时间课表与重复规则设计.md  # 学期、周次与重复事件展开
│  ├─ iTime-本人数据导出设计.md  # 用户数据快照、打包和下载
│  ├─ iTime-注册与用户状态设计.md  # 注册流程与用户状态切换
│  ├─ iTime-管理员认证设计.md  # 管理员身份及二次验证
│  ├─ iTime-订阅Occurrence单次例外设计.md  # 只修改一次订阅日程的规则
│  ├─ iTime-订阅来源计划冲突设计.md  # 订阅变更对已有计划的影响
│  ├─ iTime-详细设计文档.md  # 跨模块数据模型与业务规则总览
│  ├─ iTime-课表工作台设计.md  # 课表浏览、编辑与导入
│  ├─ iTime-账号服务设计.md  # 登录、会话与设备管理
│  ├─ iTime-账号注销设计.md  # 注销撤销期与数据清理
│  ├─ iTime-通用同步设计.md  # 快照、变更事件及冲突处理
│  └─ iTime-邮箱验证与DeepSeek接入设计.md  # 邮件验证与模型服务接入
├─ 部署/
│  └─ iTime-服务器Docker部署.md  # 容器服务拓扑、配置和维护说明
├─ 需求/
│  ├─ iTime-AI工具链与长期记忆.md  # AI 工具与记忆边界
│  ├─ iTime-PRD分析与缺口.md  # 梳理初版需求差异
│  ├─ iTime-范围与AI融合重构v2.md  # 追溯导航与 AI 融合调整
│  ├─ iTime-需求规格说明书.md  # 现行需求编号、行为和边界
│  ├─ iTime-需求访谈问题清单.md  # 记录待确认的产品问题
│  ├─ iTime-需求追踪矩阵.md  # 连接需求、实现、用例和证据
│  └─ 原始PRD-V1.0.md  # 历史输入原文
├─ 验收/
│  ├─ README.md  # 查找验收材料
│  ├─ iTime-Web实施与验证.md  # 按阶段记录实施和验证事实
│  ├─ iTime-产品验收清单.md  # 交付条件与范围
│  └─ iTime-测试执行记录.md  # 按环境记录实际执行结果
└─ README.md  # 需求、设计、计划与证据的总索引
```

### 课程材料归档

[返回目录速查](#目录速查)

本节仅列课程材料的文件用途。这些归档、报告和记录不参与 iTime 应用构建。

```text
对抗实验/
├─ 对方版本/
│  ├─ README.md  # 本目录材料说明
│  ├─ V001-19e04d3-source.tar.xz  # 版本源文件归档
│  ├─ V001-source-manifest.json  # 归档版本及内容清单
│  ├─ V002-cc4c1f4-source.tar.xz.part01  # 版本归档分卷 01
│  ├─ V002-cc4c1f4-source.tar.xz.part02  # 版本归档分卷 02
│  ├─ V002-cc4c1f4-source.tar.xz.part03  # 版本归档分卷 03
│  ├─ V002-cc4c1f4-source.tar.xz.part04  # 版本归档分卷 04
│  ├─ V002-cc4c1f4-source.tar.xz.part05  # 版本归档分卷 05
│  ├─ V002-cc4c1f4-source.tar.xz.part06  # 版本归档分卷 06
│  ├─ V002-cc4c1f4-source.tar.xz.part07  # 版本归档分卷 07
│  └─ V002-source-manifest.json  # 归档版本及内容清单
├─ 工具/
│  ├─ README.md  # 课程配套工具说明
│  ├─ capture_browser.cjs  # 浏览器记录脚本
│  ├─ restore_v002_archive.py  # 归档整理脚本
│  ├─ retest_fixed_browser.cjs  # 浏览器结果记录脚本
│  ├─ retest_fixed_export.py  # 导出结果记录脚本
│  ├─ run_local_review.py  # 本地记录工具
│  ├─ start_local_demo.ps1  # 本地演示脚本
│  └─ verify_evidence.py  # 证据文件核对工具
├─ 支撑证据/
│  ├─ 复测20261227/
│  │  ├─ 01-first-1000.png  # 页面截图记录
│  │  ├─ 02-complete-1005.png  # 页面截图记录
│  │  ├─ 03-failure-retry.png  # 页面截图记录
│  │  ├─ SHA256SUMS.txt  # 文件校验值清单
│  │  ├─ audit-unittest.json  # 结构化结果记录
│  │  ├─ audit-unittest.txt  # 运行输出存档
│  │  ├─ browser-results.json  # 结构化结果记录
│  │  ├─ csv-verification.json  # 结构化结果记录
│  │  ├─ http-first-1000.csv  # 表格形式的存档数据
│  │  ├─ http-next-5.csv  # 表格形式的存档数据
│  │  ├─ http-results.json  # 结构化结果记录
│  │  ├─ http-transcript.json  # 结构化结果记录
│  │  ├─ retry-first-page.csv  # 表格形式的存档数据
│  │  ├─ round-1-part-1.csv  # 表格形式的存档数据
│  │  ├─ round-1-part-2.csv  # 表格形式的存档数据
│  │  ├─ round-2-part-1.csv  # 表格形式的存档数据
│  │  ├─ round-2-part-2.csv  # 表格形式的存档数据
│  │  └─ version-binding.json  # 材料与版本对应记录
│  ├─ 对方修复反馈/
│  │  ├─ 反馈原文提取.md  # 课程文档 · 反馈原文提取
│  │  ├─ 来源与范围.json  # 结构化结果记录
│  │  └─ 课程对抗反馈-审计导出修复与复测结果.docx  # 课程文档 · 课程对抗反馈-审计导出修复与复测结果
│  ├─ 运行20261212/
│  │  ├─ browser/
│  │  │  ├─ 01-desktop-workbench.png  # 页面截图记录
│  │  │  ├─ 02-normal-flow-evidence.png  # 页面截图记录
│  │  │  ├─ 03-audit-csv-download.png  # 页面截图记录
│  │  │  ├─ 04-viewport-390.png  # 页面截图记录 · 390 px
│  │  │  └─ 04-viewport-768.png  # 页面截图记录 · 768 px
│  │  ├─ 已恢复图片SHA256SUMS.txt  # 文件校验值清单
│  │  └─ 执行过程与限制.md  # 课程文档 · 执行过程与限制
│  ├─ 运行20261216/
│  │  ├─ browser/
│  │  │  ├─ 01-desktop-workbench.png  # 页面截图记录
│  │  │  ├─ 02-normal-flow-evidence.png  # 页面截图记录
│  │  │  ├─ 03-audit-csv-download.png  # 页面截图记录
│  │  │  ├─ 04-viewport-1440.png  # 页面截图记录 · 1440 px
│  │  │  ├─ 04-viewport-390.png  # 页面截图记录 · 390 px
│  │  │  ├─ 04-viewport-768.png  # 页面截图记录 · 768 px
│  │  │  ├─ browser-results.json  # 结构化结果记录
│  │  │  └─ downloaded-audit.csv  # 表格形式的存档数据
│  │  ├─ http/
│  │  │  ├─ alerts-1000-of-1005.csv  # 表格形式的存档数据
│  │  │  ├─ audit-1000-of-1005.csv  # 表格形式的存档数据
│  │  │  ├─ http-evidence.json  # 结构化结果记录
│  │  │  ├─ normal-flow.json  # 结构化结果记录
│  │  │  └─ results.json  # 结构化结果记录
│  │  ├─ regression/
│  │  │  ├─ regression-output.txt  # 运行输出存档
│  │  │  └─ regression.json  # 结构化结果记录
│  │  ├─ SHA256SUMS.txt  # 文件校验值清单
│  │  └─ version-and-report-binding.json  # 材料与版本对应记录
│  ├─ README.md  # 本目录材料说明
│  └─ 材料恢复记录20261216.md  # 课程文档 · 材料恢复记录20261216
├─ 方案/
│  └─ 方案模板.md  # 课程文档 · 方案模板
├─ 需求变更/
│  ├─ CR-20261216-01-回应与验收记录.md  # 课程文档 · CR-20261216-01-回应与验收记录
│  └─ CR-20261216-01-审计导出完整性需求变更.md  # 课程文档 · CR-20261216-01-审计导出完整性需求变更
├─ 验证报告/
│  ├─ 20261212本地运行与对抗验证报告.md  # 课程文档 · 20261212本地运行与对抗验证报告
│  ├─ 20261216本地复测与材料恢复报告.md  # 课程文档 · 20261216本地复测与材料恢复报告
│  ├─ 20261227修复版独立复测报告.md  # 课程文档 · 20261227修复版独立复测报告
│  └─ 报告模板.md  # 课程文档 · 报告模板
├─ README.md  # 课程材料索引
├─ iTime-对抗实验与修复复测综合报告.docx  # 综合报告文档
├─ 交付检查20261216.md  # 交付前检查记录
├─ 交付计划.md  # 交付安排
├─ 初步复核报告.md  # 初步复核记录
└─ 提交作业清单.md  # 作业材料清单
```

### 本机生成目录

[返回目录速查](#目录速查)

以下路径与具体电脑和运行环境有关，按用途归类。目录树没有展开第三方库内部文件、临时数据库、构建中间文件或私人配置。

| 路径 | 用途 |
| --- | --- |
| `.git/` | Git 历史、索引和合并状态 |
| `.local/`、`.env.local` | 本机运行配置、证书等私有数据 |
| `output/`、`00 iTime 双击打开.lnk` | 本机生成的交付文件、启动工具和快捷方式 |
| `.tmp/`、`.ruff_cache/`、`server/.pytest_cache/`、`__pycache__/` | 临时文件、代码检查和测试缓存 |
| `server/.venv/`、`server/pytest-of-*/`、`server/itime-web-services-*/` | Python 依赖与测试运行环境 |
| `web/node_modules/`、`web/dist/` | 安装的前端依赖与构建产物 |
| `android/.gradle/`、`android/.kotlin/`、`android/local.properties` | Gradle 与 Kotlin 缓存、本机 SDK 设置 |
| `android/app/build/` | 编译中间文件、生成代码、APK 和测试报告 |

目录随开发变化。新增业务文件时，按所在模块更新文件树、功能速查与文件数。
