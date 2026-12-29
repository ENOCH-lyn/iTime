# iTime 个性化学习推荐

## 使用范围

导航栏新增“个性化学习推荐”，Web 路由为 /learning。用户创建课程，说明学科、目标和个人困难，上传资料后选择可用时间与当前精力，取得一个有原文依据的具体学习动作。点击开始后使用 iTime 计时，结束后记录完成、部分完成或卡住。下一次推荐读取该课程的近期反馈。

`/learning` 默认进入 `/learning/home`。学习、日志、项目与资料子页分别为 `study`、`journal`、`project`、`library`。

这是 Web 首版。原生 Android 的导航和离线同步未接入此功能。课程与任务管理目前各自保留实体，学习计时以推荐标题记录，并在学习记录中关联专注会话，不会自动生成日程或任务。

## 复用与数据边界

学习内核与规划器已内置。0062_study 新增课程关联、学习日志、项目表。学期与课表变化不会级联删除学习课程。学习进度取实际学习时间排序的日志，自评掌握单独统计。课程资料按关键词检索，按账号隔离。项目模型和依赖检查位于 server/src/itime/project_planner，AI 生成与日志整理均走全局对话队列。手动操作无需模型。

iTime 管理鉴权、课程持久化、AI 服务配置、额度、作业执行与专注计时。资料按账号保存到 PostgreSQL 的 learning_courses，推荐及证据快照保存到 learning_runs。模块不会连接 Pxplore 的单用户 MongoDB，也不读取其密钥。新模块只使用标准库，当前检索为 BM25 关键词排序，未接入 BGE、Qdrant、SFT 或 GRPO。安装这些服务不是本功能的前置条件。

个人状态包含用户自述与实际反馈统计。完成记录不会换算成掌握度或医疗判断。课程之间的反馈分开，已有 iTime 长期记忆仍受原设置控制。生成提示中的资料不进入自动的显式记忆提取。

## 数据与操作

- LearningCourse 保存课程标题、学科、目标、自述、材料片段、反馈与版本。
- LearningRun 保存来源片段、请求条件、AI 回应关联、开始后的推荐快照、专注关联和反馈。
- 创建与更新课程、生成推荐使用操作编号，课程修改和资料写入要求版本匹配。
- AI 在现有 conversation 作业中以 text 模式执行，继承配置、额度预留、失败处理及取消入口。生成中的请求在原 AI 会话中也可查看。
- 输入支持现有文档提取器的 PDF、DOCX、TXT、MD、CSV 和图片，每份最多 10 MB，提取前 12000 字。最多 20 份材料。超过范围明确显示截断。
- 当前原文位置是提取文本中的字符范围，不伪造 PDF 页码。移除材料不修改已开始或已反馈推荐的快照。
- 推荐必须有标题、理由、1 至 5 个操作、完成条件、预计分钟数、来源编号与逐字引用。服务校验来源与时间范围，语义适合性仍需用户判断。
- 用户点开始才建立专注会话。用户点反馈才改变学习记录。运行中的计时必须先结束，反馈不可重复累计。
- 导出课程提供 JSON，含材料快照与反馈。新记录目前不进入原有全账号压缩包导出，使用本页专用导出。

## 接口与代码

所有接口在 /api/v1/learning 下，沿用账号 Cookie、CSRF 和所有权检查。

| 路径 | 方法与用途 |
| --- | --- |
| /courses | GET 列表，POST 创建 |
| /courses/{id} | PATCH 更新目标或自述 |
| /courses/{id}/materials | POST 上传资料 |
| /courses/{id}/materials/{material_id} | DELETE 移除当前材料 |
| /courses/{id}/history | GET 最近 20 次推荐 |
| /courses/{id}/export | GET 课程及学习证据 |
| /courses/{id}/recommend | POST 生成推荐 |
| /runs/{id} | GET 状态、来源与结果 |
| /runs/{id}/start | POST 开始专注 |
| /runs/{id}/feedback | POST 反馈 |
| /timetable、/timetable/{series_id} | GET 查看课表，POST 关联课程，DELETE 解除关联并保留日志 |
| /logs、/courses/{cid}/logs、/courses/{cid}/logs/{lid} | GET 查询，POST 新建，PATCH 编辑，DELETE 按版本删除 |
| /log-drafts、/log-drafts/{mid} | POST 提交整理请求，GET 查询草稿 |
| /knowledge、/projects/file | GET 检索资料，POST 处理项目文件 |
| /projects、/projects/{pid} | GET 列表或详情，POST 新建，PUT 更新，DELETE 删除学习项目 |

服务代码位于 [learning](../../server/src/itime/learning)，数据库升级为 [0061_learning.py](../../server/src/itime/migrations/versions/0061_learning.py)。页面为 [LearningPage.vue](../../web/src/pages/LearningPage.vue)，导航配置为 [product-navigation.ts](../../web/src/lib/product-navigation.ts)。测试在 [test_learning.py](../../server/tests/test_learning.py) 与 [learning.spec.ts](../../web/e2e/learning.spec.ts)。

[0062_study](../../server/src/itime/migrations/versions/0062_study.py) 在 0061 上增加 `learning_course_links`、`learning_logs` 与 `learning_projects`。接口见[课表与日志](../../server/src/itime/learning/journal.py)和[项目规划](../../server/src/itime/project_planner/router.py)。学习项目与任务项目分开管理，删除学习项目后已转出的待办应保留。

## 配置与故障处理

升级数据库至 0062_study，重启后端及 Worker 并构建 Web。直接保存日志、手动规划无需模型。推荐、整理和生成使用 iTime 已发布的全局对话配置与额度。资料检索使用本地关键词排序。运行时不加载外部学习脚本。
