# iTime 计划索引

更新：2026-12-28。本目录只保存计划的**背景、任务和完成情况**；命令、代码、逐项测试输出和提交明细属于验收日志或[档案](../档案/实施细目/)。格式与检查规则见 [AI 控制层规范](../规范/AI控制层规范.md) 第 4 节。

状态口径：`未开始`、`进行中`、`已完成`、`已移出范围`、`已阻塞`。“已完成”必须链接到验收日志章节；`已移出范围` 链接到范围决定，不再作为交付缺项。

<!-- plans:start -->

| 计划 | 阶段 | 状态 | 证据 |
| --- | --- | --- | --- |
| [iTime-开发总计划.md](iTime-开发总计划.md) | M1–M9 | 已完成 | [M8-A：固定资源性能与容量基线](../验收/iTime-Web实施与验证.md#m8-a固定资源性能与容量基线) |
| [iTime-邮箱验证与DeepSeek接入实施计划.md](iTime-邮箱验证与DeepSeek接入实施计划.md) | M2–M3 | 已完成 | [M2-A：邮箱账号与设备会话服务](../验收/iTime-Web实施与验证.md#m2-a邮箱账号与设备会话服务) |
| [iTime-M3任务实例补做Web实施计划.md](iTime-M3任务实例补做Web实施计划.md) | M3 | 已完成 | [M3-Q：重复任务实例关联补做 Web 入口](../验收/iTime-Web实施与验证.md#m3-q重复任务实例关联补做-web-入口) |
| [iTime-M3时间课表实施计划.md](iTime-M3时间课表实施计划.md) | M3 | 已完成 | [M3-C：用户时区、学期与节次服务](../验收/iTime-Web实施与验证.md#m3-c用户时区学期与节次服务) |
| [iTime-M3订阅Occurrence单次例外实施计划.md](iTime-M3订阅Occurrence单次例外实施计划.md) | M3 | 已完成 | [M3-R：订阅 occurrence 单次例外](../验收/iTime-Web实施与验证.md#m3-r订阅-occurrence-单次例外) |
| [iTime-M4AI备用服务路由实施计划.md](iTime-M4AI备用服务路由实施计划.md) | M4 | 已完成 | [M4-G：AI 能力级备用服务路由](../验收/iTime-Web实施与验证.md#m4-gai-能力级备用服务路由) |
| [iTime-M4全局AI对话实施计划.md](iTime-M4全局AI对话实施计划.md) | M4 | 已完成 | [M4-A：全局 AI 多会话与可恢复文本流服务](../验收/iTime-Web实施与验证.md#m4-a全局-ai-多会话与可恢复文本流服务) |
| [iTime-M4公开链接实施计划.md](iTime-M4公开链接实施计划.md) | M4 | 已完成 | [M4-F：任务公开链接受限读取](../验收/iTime-Web实施与验证.md#m4-f任务公开链接受限读取) |
| [iTime-M4用户额度账本实施计划.md](iTime-M4用户额度账本实施计划.md) | M4 | 已完成 | [M4-E：AI 用户每日额度与管理账本](../验收/iTime-Web实施与验证.md#m4-eai-用户每日额度与管理账本) |
| [iTime-M5执行与困难实施计划.md](iTime-M5执行与困难实施计划.md) | M5 | 已完成 | [M5-C：专注执行、困难记录与局部离线恢复](../验收/iTime-Web实施与验证.md#m5-c专注执行困难记录与局部离线恢复) |
| [iTime-M5提案与规划实施计划.md](iTime-M5提案与规划实施计划.md) | M5 | 已完成 | [M5-A：AI 提案与日周规划服务](../验收/iTime-Web实施与验证.md#m5-aai-提案与日周规划服务) |
| [iTime-M5订阅来源计划冲突实施计划.md](iTime-M5订阅来源计划冲突实施计划.md) | M5 | 已完成 | [M5-E：订阅来源更新后的已确认计划冲突](../验收/iTime-Web实施与验证.md#m5-e订阅来源更新后的已确认计划冲突) |
| [iTime-M6个人统计实施计划.md](iTime-M6个人统计实施计划.md) | M6 | 已完成 | [M6-D：个人日周月统计](../验收/iTime-Web实施与验证.md#m6-d个人日周月统计) |
| [iTime-M6任务与困难语音转写实施计划.md](iTime-M6任务与困难语音转写实施计划.md) | M6 | 已完成 | [M6-I：任务名称与困难正文语音转写](../验收/iTime-Web实施与验证.md#m6-i任务名称与困难正文语音转写) |
| [iTime-M6复盘与记忆实施计划.md](iTime-M6复盘与记忆实施计划.md) | M6 | 已完成 | [M6-C：单日复盘与确认式长期记忆](../验收/iTime-Web实施与验证.md#m6-c单日复盘与确认式长期记忆) |
| [iTime-M6日历生命周期实施计划.md](iTime-M6日历生命周期实施计划.md) | M6 | 已完成 | [M6-H：日历系列与 ICS 订阅源 30 天生命周期](../验收/iTime-Web实施与验证.md#m6-h日历系列与-ics-订阅源-30-天生命周期) |
| [iTime-M6本人数据导出实施计划.md](iTime-M6本人数据导出实施计划.md) | M6 | 已完成 | [M6-E：本人完整数据导出](../验收/iTime-Web实施与验证.md#m6-e本人完整数据导出) |
| [iTime-M6账号注销实施计划.md](iTime-M6账号注销实施计划.md) | M6 | 已完成 | [M6-G：7 天可撤销账号注销](../验收/iTime-Web实施与验证.md#m6-g7-天可撤销账号注销) |
| [iTime-M6通用同步实施计划.md](iTime-M6通用同步实施计划.md) | M6 | 已完成 | [M6-F：通用同步与有界离线恢复](../验收/iTime-Web实施与验证.md#m6-f通用同步与有界离线恢复) |
| [iTime-AI Agent对话编排实施计划.md](iTime-AI%20Agent对话编排实施计划.md) | M7 | 已完成 | [M7-E：AI 课表统一导入与 Agent 闭环](../验收/iTime-Web实施与验证.md#m7-eai-课表统一导入与-agent-闭环) |
| [iTime-AI控制层复核实施计划.md](iTime-AI控制层复核实施计划.md) | M7 | 已完成 | [控制层复核日志](../验收/iTime-Web实施与验证.md#m7-byai控制层复核与上传准备) |
| [iTime-AI课表统一导入实施计划.md](iTime-AI课表统一导入实施计划.md) | M7 | 已完成 | [M7-E：AI 课表统一导入与 Agent 闭环](../验收/iTime-Web实施与验证.md#m7-eai-课表统一导入与-agent-闭环) |
| [iTime-ChatFirst界面重构实施计划.md](iTime-ChatFirst界面重构实施计划.md) | M7 | 已完成 | [M7-F：Chat-first 界面重构与视觉门禁](../验收/iTime-Web实施与验证.md#m7-fchat-first-界面重构与视觉门禁) |
| [iTime-ElementPlus与文案迁移实施计划.md](iTime-ElementPlus与文案迁移实施计划.md) | M7 | 已完成 | [M7-BQ：Material 3 界面重写](../验收/iTime-Web实施与验证.md#m7-bqmaterial-3-界面重写) |
| [iTime-M7完整Web闭环实施计划.md](iTime-M7完整Web闭环实施计划.md) | M7 | 已完成 | [M7-D：完整 Web 用户闭环与真实 Chrome/Edge 兼容](../验收/iTime-Web实施与验证.md#m7-d完整-web-用户闭环与真实-chromeedge-兼容) |
| [iTime-后台日志与离线冲突处理实施计划.md](iTime-后台日志与离线冲突处理实施计划.md) | M7-GS | 已完成 | [后台日志与离线冲突复测](../验收/iTime-Web实施与验证.md#m7-gs后台日志与离线冲突处理) |
| [iTime-M8备份与恢复实施计划.md](iTime-M8备份与恢复实施计划.md) | M8 | 已移出范围 | [范围收敛决定](../需求/iTime-需求规格说明书.md) |
| [iTime-M8性能与容量基线实施计划.md](iTime-M8性能与容量基线实施计划.md) | M8 | 已完成 | [M8-A：固定资源性能与容量基线](../验收/iTime-Web实施与验证.md#m8-a固定资源性能与容量基线) |
| [iTime-learning实施计划.md](iTime-learning实施计划.md) | M9 | 已完成 | [验证记录](../验收/iTime-Web实施与验证.md#m9-a个性化学习推荐融合) |

<!-- plans:end -->

## 使用方式

- 新建计划：`python scripts/ai/cli.py new-plan --stage M9 --title "..."`，自动生成骨架并登记本索引。
- 更新索引：修改计划元数据或证据后运行 `python scripts/ai/cli.py plan-index --write`；提交前运行 `python scripts/ai/cli.py docs` 校验。
- 历史版本的详细任务、命令和代码见[实施细目](../档案/实施细目/)；当前计划不复制这些内容。
- 计划状态与日志不一致时，以日志中的真实执行结果为准，先修正日志再改计划状态。
